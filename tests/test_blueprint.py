"""The shipped blueprint, run as a real automation on a registered win sensor."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from homeassistant.components import automation
from homeassistant.components.blueprint import models
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import yaml as yaml_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.swiss_lottery.const import DOMAIN

FILE = Path(__file__).parent.parent / "blueprints" / "automation" / "lottery_win_notification.yaml"


async def test_every_win_is_announced_once(hass: HomeAssistant, enable_custom_integrations) -> None:
    entry = MockConfigEntry(domain="mobile_app")
    entry.add_to_hass(hass)
    phone = dr.async_get(hass).async_get_or_create(config_entry_id=entry.entry_id, identifiers={("mobile_app", "x")}, name="Phone")
    win = er.async_get(hass).async_get_or_create("binary_sensor", DOMAIN, "entry_win", suggested_object_id="win").entity_id

    async def show(state: str, draw: str | None = None) -> None:
        tickets = [{"ticket": 1, "rank": "3", "prize": 10.0, "prize_text": None}] if state == "on" else []
        hass.states.async_set(win, state, {"draw_date": draw, "winning_tickets": tickets} if draw else {})
        await hass.async_block_till_done()

    await show("off", "2026-11-14")
    sent = async_mock_service(hass, "notify", "mobile_app_phone")
    extra = async_mock_service(hass, "test", "extra")
    blueprint = models.Blueprint(
        yaml_util.load_yaml(str(FILE)),
        expected_domain="automation",
        path=FILE.name,
        schema=automation.config.AUTOMATION_BLUEPRINT_SCHEMA,
    )
    assert blueprint.validate() is None
    with patch.object(models.DomainBlueprints, "_load_blueprint", return_value=blueprint):
        assert await async_setup_component(hass, "automation", {"automation": {
            "alias": "Win",
            "use_blueprint": {"path": FILE.name, "input": {
                "win_sensors": [win],
                "notify_device": phone.id,
                "extra_actions": [{"action": "test.extra", "data": {"text": "{{ message }}"}}],
            }},
        }})
        await hass.async_block_till_done()
    assert hass.states.get("automation.win").state == "on"

    await show("on", "2026-11-18")
    assert len(sent) == 1
    assert "draw of 2026-11-18" in sent[0].data["message"] and "ticket 1 won – rank 3, CHF 10.0" in sent[0].data["message"]
    assert extra[0].data["text"] == sent[0].data["message"]
    await show("unavailable")
    await show("on", "2026-11-18")  # the same win after an outage
    assert len(sent) == 1
    await show("on", "2026-11-21")  # the next draw won as well
    assert len(sent) == 2 and "2026-11-21" in sent[1].data["message"]
