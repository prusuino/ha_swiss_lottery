"""Swiss Lottery integration: published Swisslos draw results and your tickets."""
from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError

from .const import CONF_GAME, DOMAIN, GAME_NAMES
from .coordinator import DATA_ENTRIES, SwissLotteryConfigEntry, get_coordinator, release_coordinator
from .frontend import async_serve_card

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["binary_sensor", "sensor"]


async def async_setup_entry(hass: HomeAssistant, entry: SwissLotteryConfigEntry) -> bool:
    coordinator = get_coordinator(hass)
    game: str = entry.data[CONF_GAME]
    # A game added later is not part of what the coordinator has loaded so far.
    if not await coordinator.async_ensure_game(game):
        err = coordinator.last_exception
        if isinstance(err, HomeAssistantError) and err.translation_key:
            raise ConfigEntryNotReady(
                str(err),
                translation_domain=err.translation_domain,
                translation_key=err.translation_key,
                translation_placeholders=err.translation_placeholders,
            ) from err
        raise ConfigEntryNotReady(
            f"The results of {GAME_NAMES[game]} could not be loaded",
            translation_domain=DOMAIN,
            translation_key="not_loaded",
            translation_placeholders={"game": GAME_NAMES[game]},
        ) from err
    hass.data[DOMAIN][DATA_ENTRIES].add(entry.entry_id)
    entry.runtime_data = coordinator

    await async_serve_card(hass, entry)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: SwissLotteryConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: SwissLotteryConfigEntry) -> bool:
    unloaded: bool = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        release_coordinator(hass, entry.entry_id)
    return unloaded


async def async_remove_entry(hass: HomeAssistant, entry: SwissLotteryConfigEntry) -> None:
    """An entry that never got past its setup is removed without being
    unloaded; the repair notice of the failed refreshes goes with it."""
    release_coordinator(hass, entry.entry_id)
