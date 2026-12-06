# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""v0.1.43: Tools → Settings…, every setting in one window."""
import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import preferences
import qt_stub


def load():
    with qt_stub.installed(forget=('settings_window', 'rr_account_dialog', 'updates')):
        return importlib.import_module('settings_window')


class Editor:
    """A stand-in control that keeps its value."""

    def __init__(self, value):
        self.v = value

    def isChecked(self):
        return self.v

    def setChecked(self, v):
        self.v = v

    def value(self):
        return self.v

    def setValue(self, v):
        self.v = v

    def currentData(self):
        return self.v

    def findData(self, v):
        self.pending = v
        return 0

    def setCurrentIndex(self, _i):
        self.v = getattr(self, 'pending', self.v)

    def text(self):
        return self.v

    def setText(self, v):
        self.v = v

    def setEnabled(self, on):
        self.enabled = on


class SettingsWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sw = load()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, {'XDG_CONFIG_HOME': str(Path(self.tmp.name) / 'config'),
                                      'HOME': self.tmp.name})
        env.start()
        self.addCleanup(env.stop)
        self.main = MagicMock()
        self.main.prefs = dict(preferences.DEFAULTS)

    def window(self):
        with qt_stub.installed(forget=('rr_account_dialog', 'updates', 'rr_api')):
            return self.sw.SettingsWindow(self.main)

    def test_every_preference_has_a_page(self):
        for pref in preferences.PREFS:
            self.assertIn(self.sw.page_of(pref), self.sw.PAGE_IDS, pref.key)
        for group in {p.group for p in preferences.PREFS}:
            self.assertIn(group, self.sw.GROUP_PAGES, group)

    def test_builds_every_page(self):
        w = self.window()
        self.assertEqual(set(w.stack_index), set(self.sw.PAGE_IDS))
        self.assertEqual(set(w.editors), {p.key for p in preferences.PREFS})
        for pid in self.sw.PAGE_IDS:
            w.show_page(pid)
            self.assertEqual(w.page_id, pid)

    def test_apply_saves_and_applies(self):
        w = self.window()
        w.editors = {p.key: Editor(p.default) for p in preferences.PREFS}
        w.editors['theme'].v = 'crt_amber'
        w.editors['backup_keep'].v = 9
        w.editors['font_family'].v = 'DejaVu Sans'
        w.update_store = None
        self.assertTrue(w.apply())
        saved = preferences.load()
        self.assertEqual((saved['theme'], saved['backup_keep'], saved['font_family']), ('crt_amber', 9, 'DejaVu Sans'))
        self.main.apply_appearance.assert_called_once_with()
        self.main.restart_scanner_polling.assert_called_once_with()

    def test_a_bad_value_is_not_saved(self):
        w = self.window()
        w.editors = {p.key: Editor(p.default) for p in preferences.PREFS}
        w.editors['backup_keep'].v = 1
        w.update_store = None
        self.assertFalse(w.apply())
        self.main.apply_appearance.assert_not_called()

    def test_defaults_for_one_page_only(self):
        w = self.window()
        w.editors = {p.key: Editor(p.default) for p in preferences.PREFS}
        w.editors['theme'].v = 'neon'
        w.editors['backup_keep'].v = 50
        w.page_id = 'appearance'
        w.restore_defaults()
        self.assertEqual(w.editors['theme'].v, preferences.DEFAULTS['theme'])
        self.assertEqual(w.editors['backup_keep'].v, 50)            # another page: untouched

    def test_following_the_monitor_locks_its_settings(self):
        w = self.window()
        w.editors = {p.key: Editor(p.default) for p in preferences.PREFS}
        w.follow_toggled(True)
        for key in self.sw.FOLLOWED:
            self.assertFalse(w.editors[key].enabled, key)
        self.assertFalse(hasattr(w.editors['backup_keep'], 'enabled'))
        w.follow_toggled(False)
        self.assertTrue(w.editors['theme'].enabled)

    def test_copy_from_the_monitor(self):
        w = self.window()
        w.editors = {p.key: Editor(p.default) for p in preferences.PREFS}
        with patch.object(self.sw.app_theme, 'monitor_theme', return_value={'mode': 'radar', 'accent': 'red',
                                                                          'size': 'large', 'scanlines': False}):
            w.copy_from_monitor()
        self.assertEqual((w.editors['theme'].v, w.editors['accent'].v, w.editors['text_size'].v,
                          w.editors['scanlines'].v), ('radar', 'red', 'large', False))

    def test_font_preference(self):
        pref = preferences.BY_KEY['font_family']
        self.assertTrue(pref.valid('') and pref.valid('Noto Sans'))
        self.assertFalse(pref.valid('bad\nname') or pref.valid(3) or pref.valid('x' * 201))


class MenuTests(unittest.TestCase):
    def test_theme_and_preferences_menus_moved_into_settings(self):
        source = (Path(__file__).parent / 'database_favorites_manager.py').read_text(encoding='utf-8')
        self.assertNotIn("addMenu('Theme')", source)
        self.assertNotIn("addMenu('Preferences')", source)
        self.assertIn("addAction('Settings…', self.edit_preferences)", source)


if __name__ == '__main__':
    unittest.main()
