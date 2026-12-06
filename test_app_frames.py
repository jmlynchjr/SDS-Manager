# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""v0.1.43: every SDS100 Monitor theme in SDS-Manager, with its frame round the main window."""
import importlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

import app_theme
import preferences
import qt_stub


def frames():
    with qt_stub.installed(forget=('app_frames',)):
        return importlib.import_module('app_frames')


class ThemeEngineTests(unittest.TestCase):
    def tearDown(self):
        app_theme.THEME = app_theme.Theme()

    def test_every_monitor_mode_is_offered(self):
        for mode in ('dark', 'light', 'system', 'night', 'lcars', 'crt_green', 'crt_amber', 'lcd', 'neon', 'punk',
                     'radar', 'field', 'field_coyote', 'nixie', 'vintage', 'aviation'):
            self.assertIn(mode, app_theme.THEME_MODES)
            self.assertIn(mode, preferences.BY_KEY['theme'].values)
            self.assertTrue(preferences.BY_KEY['theme'].valid(mode))

    def test_lcars_name_by_edition(self):
        import edition
        self.assertEqual(app_theme.THEME_MODES['lcars'], 'LCARS' if edition.PERSONAL else 'Starship console')

    def test_text_is_readable_on_the_main_background_in_every_mode(self):
        for mode in app_theme.THEME_MODES:
            t = app_theme.Theme(mode)
            colours = app_theme.palette_colours(t)
            ratio = app_theme.contrast(app_theme._rgb(colours['WindowText']), app_theme._rgb(colours['Window']))
            self.assertGreaterEqual(ratio, 4.5, mode)
            self.assertIn('QWidget', app_theme.stylesheet(t))

    def test_framed_modes_restyle_buttons(self):
        css = app_theme.Theme('crt_green').css('QPushButton { background:#293544; color:#e9eef5; }')
        self.assertIn('border-radius:0px', css)
        self.assertEqual(app_theme.Theme('lcars').css('QPushButton { color:#ffffff; background:#1b8a5a; }').count(
            '#000000'), 1)                     # black text on LCARS blocks


class FollowMonitorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.conf = Path(self.tmp.name) / 'Monitor110.conf'

    def test_reads_the_monitors_theme(self):
        self.conf.write_text('[General]\nport=/dev/ttyACM0\n\n[theme]\naccent=teal\nmode=crt_amber\nscanlines=false\n'
                             'size=large\n')
        self.assertEqual(app_theme.monitor_theme(self.conf),
                         {'mode': 'crt_amber', 'accent': 'teal', 'size': 'large', 'scanlines': False})

    def test_missing_or_odd_values(self):
        self.assertIsNone(app_theme.monitor_theme(self.conf))
        self.conf.write_text('[theme]\nmode=plaid\n')
        self.assertEqual(app_theme.monitor_theme(self.conf),
                         {'mode': 'dark', 'accent': 'blue', 'size': 'normal', 'scanlines': True})
        self.conf.write_text('[General]\nmode=lcars\n')
        self.assertIsNone(app_theme.monitor_theme(self.conf))


class FrameTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = frames()

    def tearDown(self):
        app_theme.THEME = app_theme.Theme()

    def test_shortcuts_are_the_managers(self):
        labels = {b[0]: b[1] for b in self.f.LCARS_SIDE_BLOCKS}
        self.assertEqual(labels, {'link': 'LINK', 'waterfall': 'LISTS', 'screen': 'KEYS', 'analyze': 'EXPORT',
                                  'settings': 'SETTINGS'})

    def test_every_frame_lays_out_with_the_managers_title(self):
        for mode in app_theme.FRAME_MODES:
            style = app_theme.frame_style(mode)
            layout = self.f.frame_layout(style, 1200, 800, 1.0, readout=['12:00:00'], link='ONLINE',
                                         values={'freq': None, 'rssi': None})
            ids = {s['id'] for s in layout['shapes']}
            self.assertTrue({'waterfall', 'screen', 'analyze', 'settings'} <= ids, mode)
            texts = ' '.join(str(t.get('text', '')) for t in layout['texts'])
            labels = ' '.join(str(s.get('label', '')) for s in layout['shapes'])
            self.assertIn('LISTS', labels + texts, mode)
            self.assertNotIn('MONITOR', texts, mode)

    def test_link_and_shortcuts(self):
        window = MagicMock()
        window.detected_scanners = []
        frame = self.f.ManagerFrame(window)
        self.assertEqual(frame.link_state(), 'OFFLINE')
        window.detected_scanners = [{'mountpoint': '/run/media/x/SDS'}]
        self.assertEqual(frame.link_state(), 'ONLINE')
        for id_, method in (('waterfall', 'edit_favorites_list'), ('screen', 'open_keys_and_tags'),
                            ('analyze', 'export_to_scanner'), ('settings', 'edit_preferences')):
            frame.activate(id_)
            getattr(window, method).assert_called_once_with()
        frame.activate('link')
        window.statusBar().showMessage.assert_called()
        self.assertEqual(frame.frame_values(), {'freq': None, 'rssi': None})

    def test_scanlines_follow_the_setting(self):
        window = MagicMock()
        frame = self.f.ManagerFrame(window)
        frame.was_active, frame.look = True, 'crt'
        window.frame_scanlines.return_value = False
        frame.sync_scanlines()
        self.assertFalse(frame.scanlines_shown)
        window.frame_scanlines.return_value = True
        frame.sync_scanlines()
        self.assertTrue(frame.scanlines_shown)

    def test_sync_in_a_framed_mode_and_back(self):
        window = MagicMock()
        window.width.return_value, window.height.return_value = 1200, 800
        window.property.return_value = None
        frame = self.f.ManagerFrame(window)
        frame.width = MagicMock(return_value=1200)
        frame.height = MagicMock(return_value=800)
        frame.text_width = lambda text, px: 0.6 * px * len(text)
        frame.setMask = MagicMock()
        app_theme.THEME = app_theme.Theme('lcars')
        frame.sync()
        self.assertTrue(frame.was_active)
        window.setContentsMargins.assert_called()
        app_theme.THEME = app_theme.Theme('dark')
        frame.sync()
        self.assertFalse(frame.was_active)
        window.setContentsMargins.assert_called_with(0, 0, 0, 0)

    def test_the_copy_matches_the_monitors_frames(self):
        source = (Path(__file__).parent / 'app_frames.py').read_text(encoding='utf-8')
        for name in ('def lcars_frame_layout', 'def crt_frame_layout', 'def aviation_frame_layout', 'class LcarsFrame',
                     'class TerminalTyper', 'class ScanlineOverlay', 'class ManagerFrame'):
            self.assertIn(name, source)
        self.assertTrue((Path(__file__).parent / 'fonts' / 'SDSSegment.ttf').exists())


if __name__ == '__main__':
    unittest.main()
