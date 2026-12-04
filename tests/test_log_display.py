"""Readable mixed-direction logs without changing raw MIDI byte sequences."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from ui.deque_log import DequeLog


class LogDisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_midi_hex_is_unchanged_and_left_to_right(self):
        log = DequeLog(None)
        message = "[MIDI IN]\nF0 44 19 01 7F F7"
        log.log(message)
        self.assertEqual(log.toPlainText(), message)
        self.assertEqual(log.document().firstBlock().next().blockFormat().layoutDirection(), Qt.LeftToRight)

    def test_persian_prose_is_rtl_and_latin_tokens_are_isolated(self):
        log = DequeLog(None)
        log.log("[ERROR] اتصال MIDI برقرار نیست")
        self.assertEqual(log.toPlainText(), "\u2066[ERROR]\u2069 اتصال \u2066MIDI\u2069 برقرار نیست")
        self.assertEqual(log.document().firstBlock().blockFormat().layoutDirection(), Qt.RightToLeft)

    def test_error_color_has_contrast_in_light_and_dark_palettes(self):
        original = self.app.palette()
        try:
            for base, expected in (("#ffffff", "#a00000"), ("#242424", "#ffb4b4")):
                palette = QPalette(original)
                palette.setColor(QPalette.Base, QColor(base))
                self.app.setPalette(palette)
                log = DequeLog(None)
                log.log("[ERROR] اتصال MIDI برقرار نیست")
                self.app.processEvents()
                formats = log.document().firstBlock().layout().formats()
                self.assertTrue(formats)
                self.assertEqual(formats[0].format.foreground().color(), QColor(expected))
        finally:
            self.app.setPalette(original)


if __name__ == "__main__":
    unittest.main()
