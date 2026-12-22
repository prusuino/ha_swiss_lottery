"""The diagnostics download must not contain the numbers of a ticket."""
from __future__ import annotations

import json
from unittest.mock import patch

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.swiss_lottery.const import CONF_GAME, CONF_TICKETS, DOMAIN, GAME_SWISSLOTTO
from custom_components.swiss_lottery.diagnostics import REDACTED, async_get_config_entry_diagnostics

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
