"""The diagnostics download must not contain the numbers of a ticket."""
from __future__ import annotations

import json
from datetime import timedelta
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.swiss_lottery.const import CONF_GAME, CONF_TICKETS, DOMAIN, GAME_SWISSLOTTO
from custom_components.swiss_lottery.diagnostics import REDACTED, _compact, async_get_config_entry_diagnostics
from custom_components.swiss_lottery.swisslos import SwisslosCommunicationError

from .test_init import RESULT


async def test_ticket_numbers_are_redacted(hass: HomeAssistant, enable_custom_integrations) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=GAME_SWISSLOTTO, title="Swiss Lotto", data={CONF_GAME: GAME_SWISSLOTTO},
        options={CONF_TICKETS: ["36 37 38 39 40 42 + 6"]},  # made up
    )
    entry.add_to_hass(hass)
    with patch("custom_components.swiss_lottery.swisslos.async_fetch_results", return_value={GAME_SWISSLOTTO: RESULT}):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    result = await async_get_config_entry_diagnostics(hass, entry)
    attributes = {e["unique_id"].removeprefix(f"{entry.entry_id}_"): e["attributes"] for e in result["entities"]}
    ticket = attributes["ticket_1"]
    assert ticket["numbers"] == ticket["bonus"] == ticket["matched"] == REDACTED
    assert ticket["draw_date"] == "2026-11-07" and ticket["won"] is False
    assert result["entry"]["options"][CONF_TICKETS] == REDACTED
    # the published draw stays readable
    assert attributes["numbers"]["numbers"] == list(RESULT.numbers) and attributes["bonus"]["bonus"] == [5]
    text = json.dumps(result)
    assert "36, 37" not in text and "36 37" not in text


async def test_a_failed_refresh_is_reported_by_its_type_only(hass: HomeAssistant, enable_custom_integrations) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=GAME_SWISSLOTTO, title="Swiss Lotto", data={CONF_GAME: GAME_SWISSLOTTO}, options={CONF_TICKETS: []}
    )
    entry.add_to_hass(hass)
    # Before the first setup there is nothing to report but the entry itself.
    assert (await async_get_config_entry_diagnostics(hass, entry))["coordinators"] == {}
    with patch("custom_components.swiss_lottery.swisslos.async_fetch_results", return_value={GAME_SWISSLOTTO: RESULT}):
        assert await hass.config_entries.async_setup(entry.entry_id)
    with patch(
        "custom_components.swiss_lottery.swisslos.async_fetch_results", side_effect=SwisslosCommunicationError("secret detail")
    ):
        await entry.runtime_data.async_refresh()
    result = await async_get_config_entry_diagnostics(hass, entry)
    coordinator = result["coordinators"]["swisslos"]
    assert coordinator["last_update_success"] is False and coordinator["last_exception"] == "UpdateFailed"
    assert coordinator["update_interval_seconds"] == 3600
    assert "secret detail" not in json.dumps(result)


def test_long_values_are_cut_and_counted() -> None:
    cut = _compact({"list": list(range(40)), "text": "x" * 500, "many": {str(n): n for n in range(30)}, "age": timedelta(minutes=2)})
    assert cut["list"][-1] == "… 15 more (40 total)" and len(cut["list"]) == 26
    assert len(cut["text"]) == 301
    assert cut["many"]["…"] == "5 more keys (30 total)"
    assert cut["age"] == 120.0
