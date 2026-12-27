"""Entity names, icons and defaults that come from the translation files:
every entity keeps the entity id, the unique id and the name it had while the
names were built in Python, in all four languages, and the two sensors few
people need start disabled on a new installation only."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.swiss_lottery.const import CONF_GAME, CONF_TICKETS, DOMAIN, GAME_EURODREAMS, GAME_EUROMILLIONS, GAME_NAMES, GAME_SWISSLOTTO
from custom_components.swiss_lottery.swisslos import ExtraGame

from .test_init import RESULT

LANGUAGES = ("en", "de", "fr", "it")
COMPONENT = Path(__file__).parent.parent / "custom_components" / DOMAIN
RESULTS = {game: replace(RESULT, game=game, extra_game=ExtraGame("Extra", "078319", 250_000.0)) for game in GAME_NAMES}
# made up; one per game
TICKETS = {GAME_SWISSLOTTO: "1 2 3 4 5 6 + 1", GAME_EUROMILLIONS: "1 2 3 4 5 + 6 7", GAME_EURODREAMS: "1 2 3 4 5 6 + 1"}

# last part of the unique id and of the entity id -> name in en, de, fr, it: what
# the integration produced before the names moved to the translation files.
COMMON = {
    "sensor:numbers": ("Winning Numbers", "Gewinnzahlen", "Numéros gagnants", "Numeri vincenti"),
    "sensor:draw_date": ("Draw Date", "Ziehungsdatum", "Date du tirage", "Data dell'estrazione"),
    "sensor:next_draw": ("Next Draw", "Nächste Ziehung", "Prochain tirage", "Prossima estrazione"),
    "sensor:ticket_1": ("Ticket 1", "Tipp 1", "Grille 1", "Schedina 1"),
    "binary_sensor:win": ("Win", "Gewinn", "Gain", "Vincita"),
}
JACKPOT = {"sensor:jackpot": ("Jackpot",) * 4}
ENTITIES = {
    GAME_SWISSLOTTO: {
        **COMMON,
        **JACKPOT,
        "sensor:bonus": ("Lucky Number", "Glückszahl", "Numéro chance", "Numero fortunato"),
        "sensor:replay": ("Replay Number", "Replay-Zahl", "Numéro Replay", "Numero Replay"),
        "sensor:extra_game": ("Joker",) * 4,
    },
    GAME_EUROMILLIONS: {
        **COMMON,
        **JACKPOT,
        "sensor:bonus": ("Stars", "Sterne", "Étoiles", "Stelle"),
        "sensor:second_chance": ("2nd Chance", "2. Chance", "2e Chance", "2a Chance"),
        "sensor:extra_game": ("Super-Star",) * 4,
    },
    GAME_EURODREAMS: {
        **COMMON,
        "sensor:bonus": ("Dream Number", "Dream-Zahl", "Numéro Dream", "Numero Dream"),
    },
}
DISABLED = {"sensor:replay", "sensor:second_chance"}


def _entry(game: str) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, unique_id=game, title=GAME_NAMES[game], data={CONF_GAME: game}, options={CONF_TICKETS: [TICKETS[game]]}
    )


async def _set_up(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    with patch("custom_components.swiss_lottery.swisslos.async_fetch_results", return_value=RESULTS):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


def _register(hass: HomeAssistant, entry: MockConfigEntry, game: str) -> None:
    """The registry of an installation that has had the integration before."""
    registry = er.async_get(hass)
    for key in ENTITIES[game]:
        domain, part = key.split(":")
        registry.async_get_or_create(
            domain, DOMAIN, f"{entry.entry_id}_{part}", suggested_object_id=f"swiss_lottery_{game}_{part}", config_entry=entry
        )


@pytest.mark.parametrize("game", list(ENTITIES))
@pytest.mark.parametrize("language", LANGUAGES)
async def test_names_and_ids_are_what_they_were(hass: HomeAssistant, enable_custom_integrations, language: str, game: str) -> None:
    hass.config.language = language
    entry = _entry(game)
    entry.add_to_hass(hass)
    _register(hass, entry, game)
    await _set_up(hass, entry)

    registry = er.async_get(hass)
    found = {f"{e.domain}:{e.unique_id.removeprefix(entry.entry_id + '_')}": e for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
    assert found.keys() == ENTITIES[game].keys()
    for key, names in ENTITIES[game].items():
        domain, part = key.split(":")
        assert found[key].entity_id == f"{domain}.swiss_lottery_{game}_{part}"
        assert found[key].original_name == names[LANGUAGES.index(language)], key
        # An entity that existed before stays enabled.
        assert found[key].disabled_by is None
        state = hass.states.get(found[key].entity_id)
        assert state is not None
        assert state.attributes["friendly_name"] == f"{GAME_NAMES[game]} {names[LANGUAGES.index(language)]}"


@pytest.mark.parametrize("game", list(ENTITIES))
async def test_only_the_details_start_disabled(hass: HomeAssistant, enable_custom_integrations, game: str) -> None:
    entry = _entry(game)
    entry.add_to_hass(hass)
    await _set_up(hass, entry)
    disabled = {
        f"{e.domain}:{e.unique_id.removeprefix(entry.entry_id + '_')}"
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    }
    assert disabled == DISABLED & ENTITIES[game].keys()
    # What they show is part of the numbers sensor, which the card reads.
    numbers = hass.states.get(f"sensor.swiss_lottery_{game}_numbers")
    assert numbers is not None and {"replay", "second_chance"} <= numbers.attributes.keys()


async def test_every_translation_key_has_a_name_and_an_icon(hass: HomeAssistant, enable_custom_integrations) -> None:
    for game in ENTITIES:
        entry = _entry(game)
        entry.add_to_hass(hass)
        _register(hass, entry, game)
    await _set_up(hass, entry)
    registry = er.async_get(hass)
    keys = {(e.domain, e.translation_key) for e in registry.entities.values() if e.platform == DOMAIN}

    def listed(file: str) -> set[tuple[str, str]]:
        entity = json.loads((COMPONENT / file).read_text(encoding="utf-8"))["entity"]
        return {(domain, key) for domain, items in entity.items() for key in items}

    assert keys == listed("strings.json")
    # The date brings the icon of its device class.
    assert keys - listed("icons.json") == {("sensor", "draw_date")}
