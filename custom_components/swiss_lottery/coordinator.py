"""One shared coordinator: once an hour it reads the results of the games
that have a config entry, one swisslos.ch page per game. A page that cannot be
read takes away its own game only.

The integration keeps one DataUpdateCoordinator per Home Assistant instance,
created by the first config entry and released by the last.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from . import swisslos
from .const import CONF_GAME, DOMAIN, GAME_NAMES, GAMES, UPDATE_INTERVAL_SECONDS
from .issues import IssueReporter, async_clear_entry_issues

# The coordinator is shared by every entry, so its issues carry this id
# instead of an entry id; they are withdrawn when the last entry goes.
SHARED_ISSUE_OWNER = "shared"

# A notice after the third failed refresh in a row, two intervals after the
# first one. Measured in time, because the setup of an entry is repeated within
# seconds: three failures alone say nothing about how long it has lasted.
NOTICE_AFTER = timedelta(seconds=2 * UPDATE_INTERVAL_SECONDS) - timedelta(minutes=5)

_LOGGER = logging.getLogger(__name__)

DATA_COORDINATOR = "coordinator"
DATA_ENTRIES = "entries"


def _update_failed(err: swisslos.SwisslosError) -> UpdateFailed:
    """The plain message for the log, the key for the translated one."""
    if isinstance(err, swisslos.SwisslosCommunicationError):
        message, key = f"swisslos.ch unreachable: {err}", "unreachable"
    else:
        message, key = f"swisslos.ch page not understood: {err}", "page_changed"
    return UpdateFailed(
        message, translation_domain=DOMAIN, translation_key=key, translation_placeholders={"error": str(err)}
    )


class SwisslosCoordinator(DataUpdateCoordinator[dict[str, swisslos.DrawResult]]):
    """Fetches the published results of the configured games once per interval."""

    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=None,  # shared by every entry on purpose
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
        )
        self.issues = IssueReporter(hass, SHARED_ISSUE_OWNER)
        self._load_lock = asyncio.Lock()
        self._failed: dict[str, swisslos.SwisslosError] = {}  # why a game could not be read
        self._logged: set[str] = set()  # the games whose failure is in the log
        self._failing_since: dict[str, datetime] = {}  # by the key of the notice

    def _games(self) -> tuple[str, ...]:
        """The games that have a config entry, in a fixed order; every game
        while no entry is known yet."""
        configured = {
            entry.data.get(CONF_GAME)
            for entry in self.hass.config_entries.async_entries(DOMAIN, include_disabled=False)
        }
        return tuple(game for game in GAMES if game in configured) or tuple(GAMES)

    async def async_ensure_game(self, game: str) -> bool:
        """Load the results unless this game is already there. Entries set up
        at the same time wait for the one refresh that covers them all."""
        async with self._load_lock:
            if self.data is None:
                await self.async_refresh()
            elif game not in self.data:
                # The other games are there: only this page is asked for.
                results = await self._read((game,))
                if results:
                    self.async_set_updated_data({**self.data, **results})
            return self.data is not None and game in self.data

    def failure(self, game: str) -> BaseException | None:
        """Why this game could not be loaded."""
        err = self._failed.get(game)
        return _update_failed(err) if err else self.last_exception

    async def _read(self, games: tuple[str, ...]) -> dict[str, swisslos.DrawResult]:
        """The results of the games whose page could be read, one page after
        the other; `_failed` tells about the others."""
        session = async_get_clientsession(self.hass)
        results: dict[str, swisslos.DrawResult] = {}
        failed: dict[str, swisslos.SwisslosError] = {}
        for game in games:
            try:
                results.update(await swisslos.async_fetch_results(session, (game,)))
            except swisslos.SwisslosError as err:
                failed[game] = err
                if isinstance(err, swisslos.SwisslosOfflineError) and not results:
                    # The server does not answer: do not wait for it again.
                    failed.update({other: err for other in games if other not in failed})
                    break
        self._failed = {game: err for game, err in self._failed.items() if game not in games} | failed
        self._update_notices()
        return results

    def _update_notices(self) -> None:
        """Raise or withdraw the notices under Repairs."""
        for key, kind, placeholders in (
            ("unreachable", swisslos.SwisslosCommunicationError, {"host": "swisslos.ch"}),
            # The page changed: that does not fix itself, an update of the
            # integration is needed.
            ("page_changed", swisslos.SwisslosParseError, {}),
        ):
            err = next((err for err in self._failed.values() if isinstance(err, kind)), None)
            if err is None:
                self._failing_since.pop(key, None)
                self.issues.clear(key)
                continue
            now = dt_util.utcnow()
            if now - self._failing_since.setdefault(key, now) >= NOTICE_AFTER:
                self.issues.raise_now(key, placeholders or {"error": str(err)})

    def _log_single_games(self) -> None:
        """One line when a single game fails, one when it is back. While every
        game fails, the coordinator itself says so."""
        for game, err in self._failed.items():
            if game not in self._logged:
                self._logged.add(game)
                _LOGGER.warning("%s could not be read, the other games go on: %s", GAME_NAMES[game], _update_failed(err))
        for game in self._logged - self._failed.keys():
            self._logged.discard(game)
            _LOGGER.info("%s can be read again", GAME_NAMES[game])

    async def _async_update_data(self) -> dict[str, swisslos.DrawResult]:
        results = await self._read(self._games())
        if self._failed and not results:
            err = next(iter(self._failed.values()))
            raise _update_failed(err) from err
        self._log_single_games()
        return results


# Every game entry shares the one coordinator; runtime_data points at it.
type SwissLotteryConfigEntry = ConfigEntry[SwisslosCoordinator]


def get_coordinator(hass: HomeAssistant) -> SwisslosCoordinator:
    """The instance-wide coordinator, created on first use."""
    store = hass.data.setdefault(DOMAIN, {})
    coordinator: SwisslosCoordinator | None = store.get(DATA_COORDINATOR)
    if coordinator is None:
        coordinator = SwisslosCoordinator(hass)
        store[DATA_COORDINATOR] = coordinator
        store[DATA_ENTRIES] = set()
    return coordinator


def release_coordinator(hass: HomeAssistant, entry_id: str) -> None:
    """Forget the coordinator once no entry uses it any more."""
    store = hass.data.get(DOMAIN)
    if not store:
        return
    store.get(DATA_ENTRIES, set()).discard(entry_id)
    if not store.get(DATA_ENTRIES):
        hass.data.pop(DOMAIN, None)
        async_clear_entry_issues(hass, SHARED_ISSUE_OWNER)
