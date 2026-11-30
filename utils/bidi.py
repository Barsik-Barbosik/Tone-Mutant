"""Helpers for displaying Latin identifiers within right-to-left prose."""
import re

_RTL_TEXT = re.compile(r"[\u0600-\u06ff\u0750-\u077f\u08a0-\u08ff]")
_LATIN_TOKEN = re.compile(r"\[[A-Za-z][A-Za-z0-9 _-]*\]|[A-Za-z][A-Za-z0-9_-]*")
_LRI, _PDI = "\u2066", "\u2069"


def has_rtl_text(text):
    return bool(_RTL_TEXT.search(text))


def isolate_latin_in_rtl(text):
    if not has_rtl_text(text):
        return text
    return _LATIN_TOKEN.sub(lambda match: _LRI + match.group() + _PDI, text)
