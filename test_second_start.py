# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""v0.1.45: a second start brings the running Manager's window back, also when it had been closed."""
import importlib
import unittest
from pathlib import Path
from unittest.mock import MagicMock

import qt_stub


class Host:
    def __init__(self, ui, visible, minimized=False):
        self.open_monitor_request = ui.MonitorLinkMixin.open_monitor_request.__get__(self)
        self.isVisible = MagicMock(return_value=visible)
        self.isMinimized = MagicMock(return_value=minimized)
        self.showNormal, self.raise_, self.activateWindow = MagicMock(), MagicMock(), MagicMock()


class SecondStartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with qt_stub.installed(forget=('monitor_link_ui',)):
            cls.ui = importlib.import_module('monitor_link_ui')

    def test_a_closed_window_is_shown_again(self):
        host = Host(self.ui, visible=False)
        host.open_monitor_request({'action': 'show'})
        host.showNormal.assert_called_once_with()
        host.raise_.assert_called_once_with()

    def test_a_minimized_window_is_restored(self):
        host = Host(self.ui, visible=True, minimized=True)
        host.open_monitor_request({'action': 'show'})
        host.showNormal.assert_called_once_with()

    def test_a_window_on_screen_is_only_raised(self):
        host = Host(self.ui, visible=True)
        host.open_monitor_request({'action': 'show'})
        host.showNormal.assert_not_called()
        host.raise_.assert_called_once_with()

    def test_the_second_start_says_what_it_did(self):
        source = (Path(__file__).parent / 'database_favorites_manager.py').read_text(encoding='utf-8')
        self.assertIn('SDS-Manager is already running', source)
        self.assertIn('pkill -f database_favorites_manager', source)


if __name__ == '__main__':
    unittest.main()
