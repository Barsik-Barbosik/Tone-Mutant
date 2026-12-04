"""Application and native Qt translations, backed by Qt Linguist catalogs."""
import configparser
import os
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator

from utils.utils import resource_path

_language = "en"
_LOCALE_PATTERN = re.compile(r"[a-z]{2,3}(?:_[A-Za-z0-9]+)*")


@lru_cache(maxsize=8)
def available_languages(directory=None):
    """Discover Qt Linguist source catalogs; English is the source language."""
    directory = Path(directory) if directory is not None else Path(resource_path("translations"))
    languages = [("English", "en")]
    for path in sorted(directory.glob("app_*.ts")):
        code = path.stem.removeprefix("app_")
        if code == "en" or not _LOCALE_PATTERN.fullmatch(code):
            continue
        name = QLocale(code).nativeLanguageName() or code
        languages.append((name.capitalize(), code))
    return languages


@lru_cache(maxsize=32)
def _normalize_language(value):
    value = value.strip().replace("-", "_")
    if not _LOCALE_PATTERN.fullmatch(value):
        return "en"
    available = {code.lower(): code for _, code in available_languages()}
    return available.get(value.lower(), available.get(value.split("_")[0].lower(), "en"))


def load_language(path):
    global _language
    config = configparser.ConfigParser()
    config.read(path, encoding="utf-8")
    _language = _normalize_language(config.get("Interface", "Language", fallback="en"))
    return _language


def save_language(path, language):
    if language not in {code for _, code in available_languages()}:
        raise ValueError("Unsupported language")
    config = configparser.ConfigParser()
    config.read(path, encoding="utf-8")
    if not config.has_section("Interface"):
        config.add_section("Interface")
    config.set("Interface", "Language", language)
    with open(path, "w", encoding="utf-8") as output:
        config.write(output)


def current_language():
    return _normalize_language(os.environ.get("TONE_MUTANT_LANGUAGE", _language))


def is_spanish():
    return current_language().split("_")[0] == "es"


@lru_cache(maxsize=None)
def _catalog(code):
    directory = Path(resource_path("translations"))
    translator = QTranslator()
    if code == "en":
        return translator, None
    ts_path = directory / f"app_{code}.ts"
    keys = []
    entries = {}
    if ts_path.is_file():
        root = ET.parse(ts_path).getroot()
        for context in root.findall("context"):
            context_name = context.findtext("name")
            for message in context.findall("message"):
                source = message.findtext("source")
                translation = message.find("translation")
                if (not source or translation is None or not translation.text
                        or translation.get("type") in {"unfinished", "vanished", "obsolete"}):
                    continue
                entries[(context_name, source)] = translation.text
                if context_name == "ToneMutant":
                    keys.append(source)
    if not translator.load(str(directory / f"app_{code}.qm")):
        translator = _SourceCatalog(entries)
    keys = [key for key in keys if key and len(key) >= 3]
    if not keys:
        return translator, None
    pattern = "|".join(
        (r"(?<!\w)" if key[0].isalnum() else "") + re.escape(key)
        + (r"(?!\w)" if key[-1].isalnum() else "")
        for key in sorted(keys, key=len, reverse=True)
    )
    return translator, re.compile(pattern)


class _SourceCatalog:
    """Read Qt Linguist source catalogs when running without compiled artifacts."""

    def __init__(self, entries):
        self.entries = entries

    def translate(self, context, source):
        return self.entries.get((context, source), "")


def tr(text):
    if text is None:
        return ""
    return _translate(str(text), current_language())


@lru_cache(maxsize=8192)
def _translate(text, language):
    translator, fragments = _catalog(language)
    translated = translator.translate("ToneMutant", text)
    if translated:
        return translated
    stripped = text.strip()
    translated = translator.translate("ToneMutant", stripped)
    if translated:
        return text.replace(stripped, translated, 1)
    if fragments is None:
        return text
    return fragments.sub(lambda match: translator.translate("ToneMutant", match.group()) or match.group(), text)


def parameter_help(parameter):
    description = (parameter.description or "").strip()
    if current_language() == "en":
        return description or "Adjust {} using the values available in this control.".format(parameter.name)
    translated = _catalog(current_language())[0].translate("ToneMutant", description)
    if translated:
        return translated
    return tr("Adjust {}. See the values available in this control.").format(tr(parameter.name).lower())


def install_qt_language(app, language=None):
    """Install Qt's native dialog translations, if one exists for the language."""
    code = _normalize_language(language or current_language())
    previous = getattr(app, "native_translator", None)
    if previous is not None:
        app.removeTranslator(previous)
        del app.native_translator
    locale = QLocale(code)
    QLocale.setDefault(locale)
    app.setLayoutDirection(locale.textDirection())
    if code == "en":
        return True
    translator = QTranslator(app)
    locations = [Path(resource_path("translations")), Path(QLibraryInfo.path(QLibraryInfo.TranslationsPath))]
    for directory in locations:
        for locale in (code, code.split("_")[0]):
            if translator.load(str(directory / f"qtbase_{locale}.qm")):
                app.installTranslator(translator)
                app.native_translator = translator
                return True
    return False


def install_qt_spanish(app):
    """Compatibility helper for the existing Spanish startup check."""
    result = install_qt_language(app, "es")
    if result:
        app.spanish_translator = app.native_translator
    return result


def module_help(module):
    if current_language() == "en":
        return module.description or "Audio processing: {}. Adjust its parameters with the controls.".format(module.name)
    description = _catalog(current_language())[0].translate("DSPDescriptions", module.name)
    if description:
        return description
    if "EQ" in module.name or module.name == "Tone Control":
        return tr("Adjust the frequency and gain of the equalizer bands.")
    if "(hidden)" in module.name:
        return tr("Experimental inherited effect. Its behavior and ranges require investigation on the CT-X800.")
    return tr("Audio processing: {}. Adjust its parameters with the controls.").format(tr(module.name))
