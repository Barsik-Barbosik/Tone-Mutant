"""Language preference and translation checks without MIDI hardware."""
import configparser
import os
import re
import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from PySide6.QtCore import QLocale, QTranslator, Qt
from PySide6.QtWidgets import QApplication

from ui.drag_and_drop_table import DragAndDropTable
from ui.file_table import FileTable
from ui.i18n import available_languages, install_qt_language, is_spanish, load_language, save_language, tr


class LanguageTests(unittest.TestCase):
    def test_languages_are_discovered_from_ts_without_compiled_files(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "app_fa.ts"
            target.write_text('<TS version="2.1" language="fa"/>', encoding="utf-8")
            self.assertEqual([code for _, code in available_languages(Path(directory))], ["en", "fa"])

    def test_compiled_catalogs_match_sources(self):
        root = Path(__file__).resolve().parents[1] / "translations"
        with tempfile.TemporaryDirectory() as directory:
            compiler = shutil.which("pyside6-lrelease")
            self.assertIsNotNone(compiler)
            for catalog in root.glob("app_*.ts"):
                output = Path(directory) / (catalog.stem + ".qm")
                subprocess.run([compiler, str(catalog), "-qm", str(output)], check=True)
                translator = QTranslator()
                self.assertTrue(translator.load(str(output)))
                tree = ET.parse(catalog)
                for context in tree.findall("context"):
                    context_name = context.findtext("name")
                    for message in context.findall("message"):
                        source = message.findtext("source")
                        translation = message.find("translation")
                        if source and translation is not None and translation.text and translation.get("type") != "unfinished":
                            self.assertEqual(translator.translate(context_name, source), translation.text, source)
                            self.assertEqual(sorted(re.findall(r"\{[^}]*\}", source)),
                                             sorted(re.findall(r"\{[^}]*\}", translation.text)), source)
                            self.assertEqual(re.findall(r"<[^>]*>", source),
                                             re.findall(r"<[^>]*>", translation.text), source)
        self.assertTrue({"es", "fa"}.issubset({code for _, code in available_languages()}))

    def test_persian_uses_rtl_and_native_translations(self):
        app = QApplication.instance() or QApplication([])
        previous = os.environ.get("TONE_MUTANT_LANGUAGE")
        try:
            os.environ["TONE_MUTANT_LANGUAGE"] = "fa"
            self.assertEqual(tr("Settings"), "تنظیمات")
            self.assertEqual(tr("Random Name"), "نام تصادفی")
            from constants.constants import ALL_DSP_MODULES
            for module in ALL_DSP_MODULES:
                self.assertNotRegex(tr(module.name), r"[A-Za-z]", module.name)
            self.assertTrue(install_qt_language(app))
            self.assertEqual(app.layoutDirection(), Qt.RightToLeft)
            self.assertEqual(next(label for label, code in available_languages() if code == "fa"), "فارسی")
            self.assertTrue(install_qt_language(app, "en"))
            self.assertEqual(app.layoutDirection(), Qt.LeftToRight)
        finally:
            if hasattr(app, "native_translator"):
                app.removeTranslator(app.native_translator)
            app.setLayoutDirection(Qt.LeftToRight)
            QLocale.setDefault(QLocale("en"))
            if previous is None:
                os.environ.pop("TONE_MUTANT_LANGUAGE", None)
            else:
                os.environ["TONE_MUTANT_LANGUAGE"] = previous

    def test_table_headers_follow_selected_language(self):
        app = QApplication.instance() or QApplication([])
        original = os.environ.get("TONE_MUTANT_LANGUAGE")
        try:
            for language, expected_file, expected_tone in (
                ("en", "File Name", "User Tone"),
                ("es", "Nombre de archivo", "Tono de usuario"),
            ):
                os.environ["TONE_MUTANT_LANGUAGE"] = language
                files = FileTable()
                tones = DragAndDropTable()
                self.assertEqual(files.horizontalHeaderItem(0).text(), expected_file)
                self.assertEqual(tones.horizontalHeaderItem(0).text(), expected_tone)
                files.close()
                tones.close()
        finally:
            if original is None:
                os.environ.pop("TONE_MUTANT_LANGUAGE", None)
            else:
                os.environ["TONE_MUTANT_LANGUAGE"] = original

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
                save_language(path, "fa")
                self.assertEqual(load_language(path), "fa")
                self.assertEqual(tr("Settings"), "تنظیمات")
                save_language(path, "en")
                load_language(path)
        finally:
            if original is not None:
                os.environ["TONE_MUTANT_LANGUAGE"] = original


if __name__ == "__main__":
    unittest.main()
