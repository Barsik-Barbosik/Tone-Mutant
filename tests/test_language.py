"""Language preference and translation checks without MIDI hardware."""
import configparser
import os
from pathlib import Path
import tempfile
import unittest

from ui.i18n import is_spanish, load_language, save_language, tr


class LanguageTests(unittest.TestCase):
    def test_default_and_persisted_language_preserve_other_settings(self):
        original = os.environ.pop("TONE_MUTANT_LANGUAGE", None)
        try:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "config.cfg"
                path.write_text("[Midi]\nInPort = Example\n", encoding="utf-8")
                self.assertEqual(load_language(path), "en")
                self.assertEqual(tr("Settings"), "Settings")
                save_language(path, "es")
                self.assertEqual(load_language(path), "es")
                self.assertTrue(is_spanish())
                self.assertEqual(tr("Settings"), "Configuración")
                config = configparser.ConfigParser()
                config.read(path, encoding="utf-8")
                self.assertEqual(config.get("Midi", "InPort"), "Example")
                save_language(path, "en")
                self.assertEqual(load_language(path), "en")
        finally:
            if original is not None:
                os.environ["TONE_MUTANT_LANGUAGE"] = original


if __name__ == "__main__":
    unittest.main()
