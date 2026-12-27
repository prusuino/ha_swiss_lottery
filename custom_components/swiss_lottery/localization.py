"""Runtime string localization (manufacturer and model of the device).

The entity names and error messages are in the translation files. Home
Assistant does not translate these two device texts, so they are looked up here,
keyed by hass.config.language, with English as the fallback.
"""
from __future__ import annotations

from homeassistant.core import HomeAssistant

SUPPORTED_LANGUAGES = ("de", "en", "fr", "it")

STRINGS: dict[str, dict[str, str]] = {
    "manufacturer": {
        "de": "Swisslos Interkantonale Landeslotterie",
        "en": "Swisslos Interkantonale Landeslotterie",
        "fr": "Swisslos Loterie intercantonale",
        "it": "Swisslos Lotteria intercantonale",
    },
    "model": {
        "de": "Veröffentlichte Ziehungsergebnisse (swisslos.ch)",
        "en": "Published draw results (swisslos.ch)",
        "fr": "Résultats de tirage publiés (swisslos.ch)",
        "it": "Risultati delle estrazioni pubblicati (swisslos.ch)",
    },
}


def t(key: str, hass: HomeAssistant) -> str:
    lang = (hass.config.language or "en").split("-")[0].lower()
    table = STRINGS[key]
    return table.get(lang) or table["en"]
