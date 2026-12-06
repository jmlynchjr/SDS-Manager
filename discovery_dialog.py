# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""Scanner Settings → Discovery Sessions… (v0.1.42): edit the Trunk Discovery sessions in discvery.cfg."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView,
                             QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTableWidget,
                             QTableWidgetItem, QVBoxLayout)

import discovery_sessions as ds

COLUMNS = ('Name', 'Favorites List', 'System', 'Site', 'System type', 'Delay', 'Logging', 'Compare to DB',
           'Record (s)', 'Time-out (s)', 'Auto store')
NOT_IN_LISTS = ' (not in the lists)'


class DiscoverySessionsDialog(QDialog):
    """One row per session. Trunk sessions are edited in the row; Conventional sessions are listed and kept."""

    def __init__(self, parent, folder, manifest_name, raw):
        super().__init__(parent)
        self.folder = folder
        self.original = raw
        self.file = ds.DiscoveryFile(raw)
        self.choices = ds.choices_from_configuration(folder)
        self.rows = []                     # {'kind', 'fields', 'widgets'} in table order
        self.saved = False
        self.setWindowTitle('Discovery Sessions — ' + manifest_name)
        layout = QVBoxLayout(self)
        intro = QLabel(
            'Trunk Discovery sessions look for talkgroups on one site of a trunked system in your Favorites Lists. '
            'Choose the list, system and site; the system type follows the system. Save keeps the sessions in '
            'this configuration; Export to Scanner sends them. Conventional Discovery sessions are listed and kept '
            'as they are (they can\'t be edited here yet). Lists, systems and sites come from the saved '
            'configuration: save the configuration first after adding a system.')
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(list(COLUMNS))
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)   # rows fit their boxes
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        for column in (1, 2, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumSize(1100, 34 + 36 * 6)      # room for six sessions: never squeezed
        layout.addWidget(self.table, 1)
        self.status = QLabel('')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        row_buttons = QHBoxLayout()
        for text, slot, tip in (('NEW SESSION', self.add_session, 'A new Trunk Discovery session'),
                                ('DUPLICATE', self.duplicate_session, 'A copy of the selected session'),
                                ('DELETE', self.delete_session, 'Remove the selected Trunk Discovery session')):
            button = QPushButton(text)
            button.setToolTip(tip)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)   # keep the focus in the session being worked on
            button.clicked.connect(slot)
            row_buttons.addWidget(button)
        row_buttons.addStretch(1)
        layout.addLayout(row_buttons)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        for s in self.file.sessions():
            self._append(s['kind'], s['fields'])
        self._update_status()
        self.resize(1240, 620)

    # ---- rows
    def _append(self, kind, fields):
        r = self.table.rowCount()
        self.table.insertRow(r)
        entry = {'kind': kind, 'fields': list(fields), 'widgets': {}}
        self.rows.append(entry)
        if kind != 'trunk':
            name = QTableWidgetItem((fields[2] if len(fields) > 2 else '') or '(Conventional)')
            name.setFlags(name.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(r, 0, name)
            note = QTableWidgetItem('Conventional Discovery: kept as it is')
            note.setFlags(note.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(r, 1, note)
            return entry
        w = entry['widgets']
        w['name'] = QLineEdit(fields[ds.P_NAME])
        w['name'].setMaxLength(ds.NAME_MAX)
        w['list'], w['system'], w['site'] = QComboBox(), QComboBox(), QComboBox()
        w['type'] = QLabel(fields[ds.P_TYPE])
        w['delay'] = self._combo(ds.DELAYS, fields[ds.P_DELAY])
        w['logging'] = self._combo(ds.LOGGING, fields[ds.P_LOGGING])
        w['compare'] = self._combo(ds.ONOFF, fields[ds.P_COMPARE])
        w['duration'] = self._spin(1, ds.DURATION_MAX, fields[ds.P_DURATION], 30)
        w['timeout'] = self._spin(0, ds.TIMEOUT_MAX, fields[ds.P_TIMEOUT], 0)
        w['timeout'].setSpecialValueText('Off')
        w['autostore'] = self._combo(ds.ONOFF, fields[ds.P_AUTOSTORE])
        for column, key in enumerate(('name', 'list', 'system', 'site', 'type', 'delay', 'logging', 'compare',
                                      'duration', 'timeout', 'autostore')):
            self.table.setCellWidget(r, column, w[key])
        self._fill(w['list'], list(self.choices), fields[ds.P_LIST])
        self._fill_systems(entry, fields[ds.P_SYSTEM], fields[ds.P_SITE])
        w['list'].currentTextChanged.connect(lambda _t, e=entry: self._fill_systems(e))
        w['system'].currentTextChanged.connect(lambda _t, e=entry: self._fill_sites(e))
        w['name'].textChanged.connect(lambda _t: self._update_status())
        return entry

    @staticmethod
    def _combo(values, current):
        box = QComboBox()
        box.addItems(list(values) + ([current] if current and current not in values else []))
        box.setCurrentText(current)
        return box

    @staticmethod
    def _spin(low, high, value, default):
        box = QSpinBox()
        box.setRange(low, high)
        box.setValue(int(value) if str(value).isdigit() and low <= int(value) <= high else default)
        box.setSuffix(' s')
        return box

    @staticmethod
    def _fill(box, names, current):
        box.blockSignals(True)
        box.clear()
        items = list(names)
        if current and current not in items:
            items.append(current + NOT_IN_LISTS)
        box.addItems(items)
        if current:
            box.setCurrentText(current if current in names else current + NOT_IN_LISTS)
        box.blockSignals(False)

    @staticmethod
    def _value(box):
        text = box.currentText()
        return text[:-len(NOT_IN_LISTS)] if text.endswith(NOT_IN_LISTS) else text

    def _fill_systems(self, entry, system=None, site=None):
        w = entry['widgets']
        systems = self.choices.get(self._value(w['list']), {})
        current = system if system is not None else (next(iter(systems), ''))
        self._fill(w['system'], list(systems), current)
        self._fill_sites(entry, site)

    def _fill_sites(self, entry, site=None):
        w = entry['widgets']
        systems = self.choices.get(self._value(w['list']), {})
        kind, sites = systems.get(self._value(w['system']), (None, []))
        current = site if site is not None else (sites[0] if sites else '')
        self._fill(w['site'], sites, current)
        if kind:
            w['type'].setText(kind)
        self._update_status()

    def _selected(self):
        """The session being worked on: the row holding the focused box, else the table's current row."""
        focus = QApplication.focusWidget()
        for index, entry in enumerate(self.rows):
            if focus is not None and any(focus is w or w.isAncestorOf(focus) for w in entry['widgets'].values()):
                return index
        row = self.table.currentRow()
        return row if isinstance(row, int) and 0 <= row < len(self.rows) else None

    def _unique_name(self, base):
        names = {self.collect_row(e)[ds.P_NAME].casefold() for e in self.rows if e['kind'] == 'trunk'}
        base = (base or 'New')[:ds.NAME_MAX - 3]
        for n in range(1, 100):
            candidate = base if n == 1 else f'{base} {n}'[:ds.NAME_MAX]
            if candidate.casefold() not in names:
                return candidate
        return base

    def add_session(self):
        lists = [n for n, systems in self.choices.items() if systems]
        if not lists:
            QMessageBox.information(self, 'Discovery Sessions', 'None of this configuration\'s Favorites Lists '
                                    'has a trunked system. Add one, save the configuration, then try again.')
            return
        list_name = lists[0]
        system, (kind, sites) = next(iter(self.choices[list_name].items()))
        template = next((self.collect_row(e) for e in self.rows if e['kind'] == 'trunk'), None)
        row = ds.new_trunk_row(self._unique_name('New'), list_name, system, kind, sites[0] if sites else '', template)
        self._append('trunk', row)
        self.table.selectRow(self.table.rowCount() - 1)
        self._update_status()

    def duplicate_session(self):
        r = self._selected()
        if r is None or self.rows[r]['kind'] != 'trunk':
            QMessageBox.information(self, 'Discovery Sessions', 'Select a Trunk Discovery session to copy.')
            return
        row = self.collect_row(self.rows[r])
        row[ds.P_NAME] = self._unique_name(row[ds.P_NAME])
        self._append('trunk', row)
        self.table.selectRow(self.table.rowCount() - 1)
        self._update_status()

    def delete_session(self):
        r = self._selected()
        if r is None or self.rows[r]['kind'] != 'trunk':
            QMessageBox.information(self, 'Discovery Sessions', 'Select a Trunk Discovery session to remove.')
            return
        self.table.removeRow(r)
        del self.rows[r]
        self._update_status()

    # ---- reading the rows back
    def collect_row(self, entry):
        if entry['kind'] != 'trunk':
            return list(entry['fields'])
        w = entry['widgets']
        row = list(entry['fields'])
        row[ds.P_NAME] = w['name'].text().strip()
        row[ds.P_LIST], row[ds.P_SYSTEM], row[ds.P_SITE] = (self._value(w['list']), self._value(w['system']),
                                                           self._value(w['site']))
        row[ds.P_TYPE] = w['type'].text()
        row[ds.P_DELAY], row[ds.P_LOGGING] = w['delay'].currentText(), w['logging'].currentText()
        row[ds.P_COMPARE], row[ds.P_AUTOSTORE] = w['compare'].currentText(), w['autostore'].currentText()
        row[ds.P_DURATION], row[ds.P_TIMEOUT] = str(w['duration'].value()), str(w['timeout'].value())
        return row

    def proposed(self):
        """(bytes, problems) for the rows as they are now."""
        candidate = ds.DiscoveryFile(self.original)
        candidate.replace_trunk_sessions([self.collect_row(e) for e in self.rows if e['kind'] == 'trunk'])
        unchanged = {tuple(s['fields']) for s in self.file.sessions() if s['kind'] == 'trunk'}
        return candidate.to_bytes(), ds.file_problems(candidate, self.choices, unchanged)

    def _update_status(self):
        trunk = sum(1 for e in self.rows if e['kind'] == 'trunk')
        conventional = len(self.rows) - trunk
        try:
            _payload, problems = self.proposed()
        except (ValueError, UnicodeError, TypeError) as exc:
            problems = [str(exc)]
        text = f'{trunk} Trunk Discovery session(s)' + (f', {conventional} Conventional (kept)' if conventional else '')
        self.status.setText(text + ('.' if not problems else '. To fix before saving: ' + problems[0]))

    def save(self):
        try:
            payload, problems = self.proposed()
        except (ValueError, UnicodeError) as exc:
            QMessageBox.warning(self, 'Discovery Sessions not saved', str(exc))
            return
        if problems:
            QMessageBox.warning(self, 'Discovery Sessions not saved', '\n'.join(problems[:12]))
            return
        if payload == self.original:
            self.accept()
            return
        lines = ds.describe_changes(self.original, payload)
        if QMessageBox.question(self, 'Save Discovery Sessions', 'These changes will be saved in this '
                                'configuration:\n\n' + '\n'.join(lines[:30]) + '\n\nThe scanner is not changed until '
                                'you Export to Scanner. Continue?') != QMessageBox.StandardButton.Yes:
            return
        try:
            ds.save_to_configuration(self.folder, payload)
        except (OSError, ValueError, UnicodeError) as exc:
            QMessageBox.warning(self, 'Discovery Sessions not saved', str(exc))
            return
        self.saved = True
        self.accept()
