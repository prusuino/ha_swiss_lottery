"""What the entities show for a draw and a ticket, and what happens while
swisslos.ch cannot be read."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.swiss_lottery import condition
from custom_components.swiss_lottery.const import CONF_GAME, CONF_TICKETS, DOMAIN, GAME_EUROMILLIONS, GAME_SWISSLOTTO
from custom_components.swiss_lottery.swisslos import (
    SwisslosCommunicationError,
    SwisslosOfflineError,
    SwisslosParseError,
    parse_result,
)

from .test_init import RESULT
from .test_swisslos_pages import page

FETCH = "custom_components.swiss_lottery.swisslos.async_fetch_results"
WIN = "binary_sensor.swiss_lottery_swisslotto_win"
NUMBERS = "sensor.swiss_lottery_swisslotto_numbers"
WINNER = "4 11 19 1 2 3 + 6"  # made up: three numbers of RESULT
LOSER = "1 2 3 4 5 6 + 6"


def _entry(hass: HomeAssistant, tickets: list[str], game: str = GAME_SWISSLOTTO) -> MockConfigEntry:
    entry = MockConfigEntry(domain=DOMAIN, unique_id=game, title=game, data={CONF_GAME: game}, options={CONF_TICKETS: tickets})
    entry.add_to_hass(hass)
    return entry


async def _set_up(hass: HomeAssistant, entry: MockConfigEntry, result=RESULT) -> None:
    with patch(FETCH, return_value={result.game: result}):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


async def _refresh(hass: HomeAssistant, entry: MockConfigEntry, **behaviour) -> None:
    with patch(FETCH, **behaviour):
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()


def _issues(hass: HomeAssistant) -> set[str]:
    return {issue_id for domain, issue_id in ir.async_get(hass).issues if domain == DOMAIN}


async def test_a_winning_ticket(hass: HomeAssistant, enable_custom_integrations) -> None:
    await _set_up(hass, _entry(hass, [LOSER, WINNER]))
    win = hass.states.get(WIN)
    assert win.state == "on"
    assert win.attributes["tickets"] == 2 and win.attributes["draw_date"] == "2026-11-07"
    assert win.attributes["winning_tickets"] == [{"ticket": 2, "rank": "3", "prize": 10.0, "prize_text": "10.00"}]
    ticket = hass.states.get("sensor.swiss_lottery_swisslotto_ticket_2")
    assert ticket.state == "3"
    assert ticket.attributes["matched"] == [4, 11, 19] and ticket.attributes["won"] is True
    assert hass.states.get("sensor.swiss_lottery_swisslotto_ticket_1").attributes["won"] is False


async def test_a_real_euromillions_draw(hass: HomeAssistant, enable_custom_integrations) -> None:
    entry = _entry(hass, [], GAME_EUROMILLIONS)
    er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_second_chance", suggested_object_id="swiss_lottery_euromillions_second_chance", config_entry=entry
    )
    result = parse_result(page(GAME_EUROMILLIONS), GAME_EUROMILLIONS)
    await _set_up(hass, entry, result)

    def state(part: str):
        return hass.states.get(f"sensor.swiss_lottery_euromillions_{part}")

    assert state("bonus").state == "5, 6" and state("bonus").attributes["bonus_kind"] == "stars"
    assert state("second_chance").state == "1, 13, 14, 18, 48"
    assert state("second_chance").attributes["ranks"][1] == {"rank": "4", "winners": 74, "prize": 950.0, "prize_text": "950.00"}
    assert state("extra_game").state == "E929L" and state("extra_game").attributes["jackpot"] == 250_000.0
    assert float(state("jackpot").state) == 54_000_000 and state("jackpot").attributes["extra_game"] == "Super-Star"
    # 19:30 in Switzerland, also for a Home Assistant in another time zone.
    assert hass.config.time_zone != "Europe/Zurich"
    assert state("next_draw").state == "2026-11-27T18:30:00+00:00"
    assert state("numbers").attributes["next_draw"] == "2026-11-27T19:30:00+01:00"
    assert state("numbers").attributes["extra_game"]["number"] == "E929L"
    assert hass.states.get("binary_sensor.swiss_lottery_euromillions_win").state == "off"


async def test_a_draw_without_extra_game(hass: HomeAssistant, enable_custom_integrations) -> None:
    await _set_up(hass, _entry(hass, []))
    extra = hass.states.get("sensor.swiss_lottery_swisslotto_extra_game")
    assert extra.state == "unknown" and "jackpot" not in extra.attributes


async def test_removed_tickets_take_their_sensors_along(hass: HomeAssistant, enable_custom_integrations) -> None:
    entry = _entry(hass, [LOSER, WINNER])
    registry = er.async_get(hass)
    # A row the integration did not number stays.
    odd = registry.async_get_or_create("sensor", DOMAIN, f"{entry.entry_id}_ticket_x", config_entry=entry).entity_id
    await _set_up(hass, entry)
    assert registry.async_get("sensor.swiss_lottery_swisslotto_ticket_2") is not None

    # Changing the tickets under Configure reloads the entry.
    with patch(FETCH, return_value={GAME_SWISSLOTTO: RESULT}):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        await hass.config_entries.options.async_configure(flow["flow_id"], {CONF_TICKETS: WINNER})
        await hass.async_block_till_done()
    assert registry.async_get("sensor.swiss_lottery_swisslotto_ticket_2") is None
    assert registry.async_get(odd) is not None
    assert hass.states.get("sensor.swiss_lottery_swisslotto_ticket_1").state == "3"
    assert hass.states.get(WIN).state == "on"


async def test_an_unusable_ticket_is_left_out_and_not_logged(hass: HomeAssistant, enable_custom_integrations, caplog) -> None:
    await _set_up(hass, _entry(hass, ["1 2 3 4 5 42 + 9", WINNER]))
    assert hass.states.get(WIN).attributes["tickets"] == 1
    assert "Ignoring ticket line 1 of Swiss Lotto: ticket_range" in caplog.text
    assert "1 2 3 4 5 42" not in caplog.text


@pytest.mark.parametrize(
    ("error", "issue", "key"),
    [
        (SwisslosCommunicationError("HTTP 503"), "unreachable_shared", "unreachable"),
        (SwisslosParseError("no numbers for swisslotto"), "page_changed_shared", "page_changed"),
    ],
)
async def test_an_outage_and_its_end(hass: HomeAssistant, enable_custom_integrations, caplog, freezer, error, issue: str, key: str) -> None:
    entry = _entry(hass, [WINNER])
    await _set_up(hass, entry)
    for _ in range(2):
        freezer.tick(3600)
        await _refresh(hass, entry, side_effect=error)
    assert hass.states.get(NUMBERS).state == hass.states.get(WIN).state == "unavailable"
    assert _issues(hass) == set()  # two failures are not worth a notice yet
    freezer.tick(3600)
    await _refresh(hass, entry, side_effect=error)
    assert _issues(hass) == {issue}
    assert caplog.text.count("Error fetching swiss_lottery data") == 1  # logged once
    failure = entry.runtime_data.last_exception
    assert (failure.translation_domain, failure.translation_key) == (DOMAIN, key)
    assert failure.translation_placeholders == {"error": str(error)}

    await _refresh(hass, entry, return_value={GAME_SWISSLOTTO: replace(RESULT, numbers=(1, 2, 3, 4, 5, 6))})
    assert hass.states.get(NUMBERS).state == "1, 2, 3, 4, 5, 6"
    assert _issues(hass) == set()


async def test_a_game_missing_from_the_results_is_unavailable(hass: HomeAssistant, enable_custom_integrations) -> None:
    entry = _entry(hass, [WINNER])
    await _set_up(hass, entry)
    await _refresh(hass, entry, return_value={})
    for state in hass.states.async_all(("sensor", "binary_sensor")):
        assert state.state == "unavailable", state.entity_id


@pytest.mark.parametrize(
    ("error", "key", "reason"),
    [
        (SwisslosCommunicationError("timeout"), "unreachable", "swisslos.ch could not be reached: timeout"),
        (RuntimeError("boom"), "not_loaded", "The results of Swiss Lotto could not be loaded."),
    ],
)
async def test_setup_is_retried_and_says_why(hass: HomeAssistant, enable_custom_integrations, error, key: str, reason: str) -> None:
    entry = _entry(hass, [])
    with patch(FETCH, side_effect=error):
        assert not await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert entry.error_reason_translation_key == key
    texts = json.loads((Path(condition.__file__).parent / "strings.json").read_text(encoding="utf-8"))["exceptions"]
    assert texts[key]["message"].format(**entry.error_reason_translation_placeholders) == reason


async def test_the_notice_goes_with_an_entry_that_never_loaded(hass: HomeAssistant, enable_custom_integrations, freezer) -> None:
    entry = _entry(hass, [])
    with patch(FETCH, side_effect=SwisslosCommunicationError("offline")):
        await hass.config_entries.async_setup(entry.entry_id)
        for _ in range(5):  # the setup is repeated within seconds
            freezer.tick(10)
            await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert _issues(hass) == set()
        freezer.tick(7200)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert _issues(hass) == {"unreachable_shared"}
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert _issues(hass) == set()


async def test_one_page_that_cannot_be_read_takes_only_its_own_game(hass: HomeAssistant, enable_custom_integrations, caplog, freezer) -> None:
    broken: dict[str, Exception] = {}

    async def fetch(_session, games):
        (game,) = games
        if game in broken:
            raise broken[game]
        return {game: replace(RESULT, game=game)}

    euro = "sensor.swiss_lottery_euromillions_numbers"
    lotto = _entry(hass, [WINNER])
    other = _entry(hass, [], GAME_EUROMILLIONS)
    with patch(FETCH, side_effect=fetch) as asked:
        assert await hass.config_entries.async_setup(lotto.entry_id)
        await hass.async_block_till_done()

        broken[GAME_SWISSLOTTO] = SwisslosParseError("no numbers for swisslotto")
        for _ in range(3):
            freezer.tick(3600)
            await lotto.runtime_data.async_refresh()
            await hass.async_block_till_done()
        assert hass.states.get(NUMBERS).state == hass.states.get(WIN).state == "unavailable"
        assert hass.states.get(euro).state.startswith("4, 11")
        assert _issues(hass) == {"page_changed_shared"}
        assert caplog.text.count("Swiss Lotto could not be read, the other games go on") == 1

        # Set up again, the entry waits for its page; the other one is not asked for.
        asked.reset_mock()
        await hass.config_entries.async_reload(lotto.entry_id)
        await hass.async_block_till_done()
        assert lotto.state is ConfigEntryState.SETUP_RETRY
        assert lotto.error_reason_translation_key == "page_changed"
        assert [call.args[1] for call in asked.call_args_list] == [(GAME_SWISSLOTTO,)]
        assert other.state is ConfigEntryState.LOADED and hass.states.get(euro).state.startswith("4, 11")

        broken.clear()
        await hass.config_entries.async_reload(lotto.entry_id)
        await hass.async_block_till_done()
        assert hass.states.get(NUMBERS).state.startswith("4, 11")
        assert _issues(hass) == set()

        # No answer at all: the server is not asked a second time.
        broken[GAME_SWISSLOTTO] = broken[GAME_EUROMILLIONS] = SwisslosOfflineError("timeout")
        asked.reset_mock()
        await lotto.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert asked.call_count == 1
        assert hass.states.get(NUMBERS).state == hass.states.get(euro).state == "unavailable"


async def test_removing_one_game_leaves_the_others_running(hass: HomeAssistant, enable_custom_integrations) -> None:
    async def fetch(_session, games):
        return {game: replace(RESULT, game=game) for game in games}

    with patch(FETCH, side_effect=fetch):
        first = _entry(hass, [])
        second = _entry(hass, [], GAME_EUROMILLIONS)
        assert await hass.config_entries.async_setup(first.entry_id)
        await hass.async_block_till_done()
        await hass.config_entries.async_remove(second.entry_id)
        await hass.async_block_till_done()
        await _refresh(hass, first, side_effect=fetch)
    assert hass.states.get(NUMBERS).state.startswith("4, 11")
    assert hass.states.get("sensor.swiss_lottery_euromillions_numbers") is None


async def test_conditions(hass: HomeAssistant, enable_custom_integrations) -> None:
    assert set(await condition.async_get_conditions(hass)) == {"ticket_has_won", "no_ticket_has_won"}
    entry = _entry(hass, [WINNER])
    await _set_up(hass, entry)
    foreign = er.async_get(hass).async_get_or_create("binary_sensor", "another_integration", "door", suggested_object_id="door").entity_id
    hass.states.async_set(foreign, "off")
    calls = {name: async_mock_service(hass, "test", name) for name in ("ticket_has_won", "no_ticket_has_won")}
    assert await async_setup_component(hass, "automation", {"automation": [
        {
            "alias": name, "trigger": {"trigger": "event", "event_type": "ask"},
            # The entity of another integration is not asked.
            "condition": {"condition": f"swiss_lottery.{name}", "target": {"entity_id": [WIN, foreign]}},
            "action": {"action": f"test.{name}"},
        }
        for name in calls
    ]})
    await hass.async_block_till_done()

    async def ask() -> tuple[int, int]:
        hass.bus.async_fire("ask")
        await hass.async_block_till_done()
        return len(calls["ticket_has_won"]), len(calls["no_ticket_has_won"])

    assert await ask() == (1, 0)
    await _refresh(hass, entry, return_value={GAME_SWISSLOTTO: replace(RESULT, numbers=(37, 38, 39, 40, 41, 42))})
    assert await ask() == (1, 1)
