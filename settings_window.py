# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""Tools → Settings… (v0.1.43): every setting of SDS-Manager in one window, with a list of pages on the left, like
SDS100 Monitor's. The scanner's own settings (Scanner Settings menu) belong to a configuration and stay there.

Pages come from preferences.PREFS (one page per group) plus Columns, RadioReference account and Updates. Save
keeps every page and closes the window, Apply keeps them and leaves it open, Cancel (or Esc) keeps nothing; the
RadioReference page keeps its account with its own Save and Test Sign-in button, as before."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QScrollArea, QSpinBox, QSplitter, QStackedWidget, QTreeWidget,
                             QTreeWidgetItem, QVBoxLayout, QWidget)

import app_theme
import preferences

# (page id, title, parent page id or None). A page whose title is a preferences group shows that group's settings.
SETTINGS_PAGES = (
    ('connection', 'Scanner connection', None),
    ('appearance', 'Appearance', None),
    ('columns', 'Columns', 'appearance'),
    ('backups', 'Backups', None),
    ('database', 'Database', None),
    ('confirmations', 'Confirmations', None),
    ('radioreference', 'RadioReference account', None),
    ('updates', 'Updates', None),
    ('diagnostics', 'Diagnostics', None),
)
PAGE_IDS = tuple(p[0] for p in SETTINGS_PAGES)
GROUP_PAGES = {'Scanner connection': 'connection', 'Appearance': 'appearance', 'Backups': 'backups',
               'Database': 'database', 'Confirmations': 'confirmations', 'Diagnostics': 'diagnostics'}
# Appearance settings that SDS100 Monitor decides while "Use SDS100 Monitor's theme" is ticked.
FOLLOWED = ('theme', 'accent', 'text_size', 'scanlines')


def page_of(pref):
    """The page a preference is shown on."""
    return GROUP_PAGES.get(pref.group, 'diagnostics')


def font_families():
    try:
        return [f for f in QFontDatabase.families() if isinstance(f, str) and not f.startswith('.')]
    except Exception:
        return []


class SettingsWindow(QWidget):
    def __init__(self, main):
        super().__init__(main, Qt.WindowType.Window)
        self.main = main
        self.setWindowTitle('Settings — SDS-Manager')
        self.resize(1000, 700)
        self.editors = {}                   # preference key → widget
        self.stack_index = {}
        self.rr_dialog = None
        self.closed = False
        outer = QVBoxLayout(self)
        intro = QLabel('Settings never change the safety checks: every write to the scanner is still validated, '
                       'backed up first, confirmed by you and reversible. The scanner\'s own settings are in the '
                       'Scanner Settings menu.')
        intro.setWordWrap(True)
        outer.addWidget(intro)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        self.nav = QTreeWidget()
        self.nav.setHeaderHidden(True)
        self.nav.setMinimumWidth(220)
        self.items = {}
        for pid, title, parent in SETTINGS_PAGES:
            item = QTreeWidgetItem([title])
            item.setData(0, Qt.ItemDataRole.UserRole, pid)
            if parent:
                self.items[parent].addChild(item)
            else:
                self.nav.addTopLevelItem(item)
            self.items[pid] = item
        self.nav.expandAll()
        self.nav.currentItemChanged.connect(
            lambda cur, _prev: cur is not None and self.show_page(cur.data(0, Qt.ItemDataRole.UserRole)))
        split.addWidget(self.nav)
        self.stack = QStackedWidget()
        self.stack.setMinimumWidth(560)
        split.addWidget(self.stack)
        split.setStretchFactor(1, 1)
        split.setSizes([240, 760])
        outer.addWidget(split, 1)
        for pid, title, _parent in SETTINGS_PAGES:
            self.stack_index[pid] = self.stack.addWidget(self.build_page(pid, title))
        bottom = QHBoxLayout()
        self.message = QLabel('')
        self.message.setWordWrap(True)
        bottom.addWidget(self.message, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Apply
                                   | QDialogButtonBox.StandardButton.RestoreDefaults
                                   | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save_and_close)
        buttons.rejected.connect(self.close)
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(lambda checked=False: self.apply())
        defaults = buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults)
        defaults.setText('Defaults for This Page')
        defaults.clicked.connect(lambda checked=False: self.restore_defaults())
        bottom.addWidget(buttons)
        outer.addLayout(bottom)
        self.page_id = None
        self.follow_toggled(self.editors['follow_monitor'].isChecked() if 'follow_monitor' in self.editors else False)

    # ---- pages ---------------------------------------------------------------------------------------------
    def scroll(self, body):
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(body)
        return area

    def build_page(self, pid, title):
        body = QWidget()
        layout = QVBoxLayout(body)
        heading = QLabel(title.upper())
        app_theme.set_css(heading, 'font-size:16px; font-weight:700;')
        layout.addWidget(heading)
        prefs = [p for p in preferences.PREFS if page_of(p) == pid]
        for part in (getattr(self, 'page_' + pid, None), prefs and (lambda lay: self.pref_form(lay, prefs)),
                     getattr(self, 'after_' + pid, None)):
            if not part:
                continue
            try:
                part(layout)
            except Exception as exc:          # a page that can't be built must not take the window down
                self.note(layout, f'Part of this page couldn\'t be shown: {exc}')
        layout.addStretch(1)
        return self.scroll(body)

    def note(self, layout, text):
        label = QLabel(text)
        label.setWordWrap(True)
        app_theme.set_css(label, f'color: {app_theme.MUTED};')
        layout.addWidget(label)
        return label

    def button(self, layout, text, slot, tip=''):
        b = QPushButton(text)
        if tip:
            b.setToolTip(tip)
        b.clicked.connect(lambda checked=False: slot())
        row = QHBoxLayout()
        row.addWidget(b)
        row.addStretch(1)
        layout.addLayout(row)
        return b

    def editor(self, pref, value):
        if pref.kind == 'bool':
            widget = QCheckBox(pref.label)
            widget.setChecked(bool(value))
        elif pref.kind == 'int':
            widget = QSpinBox()
            widget.setRange(pref.low, pref.high)
            widget.setValue(int(value))
            widget.setMinimumWidth(110)
        elif pref.kind == 'choice':
            widget = QComboBox()
            for choice in pref.values:
                widget.addItem(pref.display(choice), choice)
            index = widget.findData(value)
            widget.setCurrentIndex(index if isinstance(index, int) and index >= 0 else 0)
            widget.setMinimumWidth(220)
        elif pref.kind == 'font':
            widget = QComboBox()
            widget.addItem('System default', '')
            for family in font_families():
                widget.addItem(family, family)
            index = widget.findData(value)
            if (not isinstance(index, int) or index < 0) and value:
                widget.addItem(f'{value} (not installed)', value)
                index = widget.count() - 1
            widget.setCurrentIndex(index if isinstance(index, int) and index >= 0 else 0)
            widget.setMinimumWidth(220)
        else:
            widget = QLineEdit(value)
            widget.setMinimumWidth(260)
        if pref.help:
            widget.setToolTip(pref.help)
        return widget

    def pref_form(self, layout, prefs):
        box = QWidget()
        form = QFormLayout(box)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        for pref in prefs:
            widget = self.editor(pref, self.main.prefs.get(pref.key, pref.default))
            self.editors[pref.key] = widget
            if pref.kind == 'bool':
                widget.setMinimumHeight(widget.sizeHint().height())
                form.addRow(widget)
            else:
                label = QLabel(pref.label)
                label.setWordWrap(True)
                form.addRow(label, widget)
            if pref.help:
                note = QLabel(pref.help)
                note.setWordWrap(True)
                app_theme.set_css(note, f'color: {app_theme.MUTED};')
                form.addRow('', note)
        if 'follow_monitor' in self.editors and 'follow_monitor' in [p.key for p in prefs]:
            self.editors['follow_monitor'].toggled.connect(self.follow_toggled)
        layout.addWidget(box)

    def page_appearance(self, layout):
        self.note(layout, 'The same themes as SDS100 Monitor. The framed themes put a frame of their own round the '
                          'main window, with shortcuts to the Favorites List editor, Keys & Tags, Export to Scanner '
                          'and Settings. Changes apply to every window when you press Apply or Save.')

    def after_appearance(self, layout):
        self.button(layout, 'COPY FROM SDS100 MONITOR', self.copy_from_monitor,
                    'Sets the mode, accent, text size and scanlines to the ones SDS100 Monitor uses now')

    def copy_from_monitor(self):
        theme = app_theme.monitor_theme()
        if theme is None:
            self.message.setText("SDS100 Monitor's theme wasn't found (has it been started on this computer?).")
            return
        for key, value in (('theme', theme['mode']), ('accent', theme['accent']), ('text_size', theme['size'])):
            widget = self.editors.get(key)
            if widget is not None:
                index = widget.findData(value)
                if isinstance(index, int) and index >= 0:
                    widget.setCurrentIndex(index)
        if 'scanlines' in self.editors:
            self.editors['scanlines'].setChecked(theme['scanlines'])
        self.message.setText('Copied from SDS100 Monitor. Press Apply or Save to use it.')

    def follow_toggled(self, on):
        for key in FOLLOWED:
            widget = self.editors.get(key)
            if widget is not None:
                widget.setEnabled(not on)

    def page_columns(self, layout):
        self.note(layout, 'Which columns the two panels of the main window show, and in what order.')
        workspace = getattr(self.main, 'workspace', None)
        self.button(layout, 'DATABASE CONTENTS COLUMNS…',
                    lambda: workspace.configure_columns(workspace.detail_table, 'database'))
        self.button(layout, 'FAVORITES LIST COLUMNS…',
                    lambda: workspace.configure_columns(workspace.draft_tree, 'favorites'))

    def page_radioreference(self, layout):
        try:
            from rr_account_dialog import RRAccountDialog
            dialog = RRAccountDialog(self.main)
        except Exception as exc:               # a page that can't be built must not take the window down
            self.note(layout, f'This page couldn\'t be shown: {exc}')
            return
        dialog.setWindowFlags(Qt.WindowType.Widget)
        for button in dialog.findChildren(QPushButton):
            if button.text().replace('&', '').strip().lower() in ('close', 'cancel', 'ok'):
                button.hide()
        dialog.accept = lambda *a: None
        dialog.reject = lambda *a: None
        self.rr_dialog = dialog
        layout.addWidget(dialog, 1)

    def page_updates(self, layout):
        from updates import settings as update_settings
        store = update_settings()
        self.update_store = store
        self.update_startup = QCheckBox('Check for updates when the Manager starts')
        self.update_startup.setChecked(str(store.value('at_startup', 'true')).lower() == 'true')
        layout.addWidget(self.update_startup)
        form = QFormLayout()
        self.update_repo = QLineEdit(str(store.value('github_repo', '') or ''))
        self.update_repo.setPlaceholderText('owner/repository (leave empty to look in Downloads only)')
        self.update_repo.setMinimumWidth(300)
        form.addRow('GitHub', self.update_repo)
        layout.addLayout(form)
        self.button(layout, 'CHECK NOW…', lambda: (self.save_updates(), self.main.check_for_updates()))

    def after_backups(self, layout):
        self.button(layout, 'CLEAN UP OLD BACKUPS…', self.main.cleanup_backups)

    def after_database(self, layout):
        self.button(layout, 'CLEAN UP OLD DATABASE VERSIONS…', self.main.cleanup_database_versions)

    def after_diagnostics(self, layout):
        self.button(layout, 'OPEN LOG FOLDER', self.main.open_log_folder)

    # ---- navigation ----------------------------------------------------------------------------------------
    def show_page(self, pid):
        if pid not in self.stack_index:
            return
        self.page_id = pid
        if self.nav.currentItem() is not self.items[pid]:
            self.nav.blockSignals(True)
            self.nav.setCurrentItem(self.items[pid])
            self.nav.blockSignals(False)
        self.stack.setCurrentIndex(self.stack_index[pid])

    def show_page_now(self, page=None):
        self.show_page(page if page in PAGE_IDS else (self.page_id or 'connection'))
        self.closed = False
        self.show()
        self.raise_()
        self.activateWindow()

    # ---- saving --------------------------------------------------------------------------------------------
    def collect(self):
        values = dict(self.main.prefs)
        for pref in preferences.PREFS:
            widget = self.editors.get(pref.key)
            if widget is None:
                continue
            if pref.kind == 'bool':
                values[pref.key] = widget.isChecked()
            elif pref.kind == 'int':
                values[pref.key] = widget.value()
            elif pref.kind in ('choice', 'font'):
                values[pref.key] = widget.currentData()
            else:
                values[pref.key] = widget.text().strip()
        return values

    def save_updates(self):
        store = getattr(self, 'update_store', None)
        if store is None:
            return
        store.setValue('at_startup', 'true' if self.update_startup.isChecked() else 'false')
        store.setValue('github_repo', self.update_repo.text().strip())

    def apply(self):
        try:
            self.main.prefs = preferences.save(self.collect())
        except (ValueError, OSError) as exc:
            self.message.setText(f'Not saved: {exc}')
            app_theme.set_css(self.message, f'color: {app_theme.WARN};')
            return False
        self.save_updates()
        self.main.apply_appearance()
        self.main.restart_scanner_polling()
        self.main.refresh_scanner_panel()
        self.message.setText('✓ Saved.')
        app_theme.set_css(self.message, f'color: {app_theme.OK};')
        return True

    def save_and_close(self):
        if self.apply():
            self.close()

    def restore_defaults(self):
        """The settings of the page on show back to their defaults (saved with Apply or Save)."""
        for pref in preferences.PREFS:
            if page_of(pref) != self.page_id or pref.key not in self.editors:
                continue
            widget = self.editors[pref.key]
            if pref.kind == 'bool':
                widget.setChecked(pref.default)
            elif pref.kind == 'int':
                widget.setValue(pref.default)
            elif pref.kind in ('choice', 'font'):
                index = widget.findData(pref.default)
                widget.setCurrentIndex(index if isinstance(index, int) and index >= 0 else 0)
            else:
                widget.setText(pref.default)
        if self.page_id == 'updates' and getattr(self, 'update_store', None) is not None:
            self.update_startup.setChecked(True)
        self.message.setText('Defaults shown for this page. Press Apply or Save to keep them.')

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        changed = getattr(getattr(self.main, 'workspace', None), 'rr_account_changed', None)
        if callable(changed):
            try:
                changed()
            except Exception:
                pass
        self.main._settings_window = None
        self.closed = True
        super().closeEvent(event)
