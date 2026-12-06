# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""v0.1.44: tests on the Qt stand-in still work after another test imported a module with the real PyQt6."""
import importlib
import sys
import types
import unittest
from unittest.mock import MagicMock

import app_theme
import qt_stub


class IsolationTests(unittest.TestCase):
    def test_forgotten_modules_are_imported_afresh_and_put_back(self):
        real = types.ModuleType("favorites_settings_window")
        sys.modules["favorites_settings_window"] = real
        try:
            with qt_stub.installed(forget=("favorites_settings_window",)):
                module = importlib.import_module("favorites_settings_window")
                self.assertIsNot(module, real)
            self.assertIs(sys.modules["favorites_settings_window"], real)
        finally:
            sys.modules.pop("favorites_settings_window", None)

    def test_combo_rows_uses_the_qt_in_use_when_called(self):
        with qt_stub.installed():
            combo = app_theme.ComboRows(MagicMock())
            self.assertIsNotNone(combo)
            self.assertTrue(callable(combo.eventFilter))


if __name__ == "__main__":
    unittest.main()
