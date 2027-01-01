# Changelog

## 0.6.3 — 2027-01-01

- **Fixed: *Jackpot* for a rank that is none.** A rank whose number of winners and amount were not published yet was reported as the jackpot, for instance five correct numbers in EuroMillions. Only the top rank is the jackpot; for the others the ticket has won and the amount follows (`prize_text: amount not published`).

## 0.6.2 — 2026-12-30

- **Fixed: a dashboard with the card could jump back to the top while scrolling.** Every state change of any entity rebuilt the card, and for a moment it had no height. The card now stays in place, and its content is written only when it changes.

## 0.6.1 — 2026-12-27

- **One game that cannot be read no longer takes the others away.** If swisslos.ch answers for EuroMillions but not for Swiss Lotto, only the Swiss Lotto entities are unavailable. The log says which game it is, once when it fails and once when it is back.
- **Fixed: the repair notice could appear within seconds** when swisslos.ch could not be reached while Home Assistant started, because every repeated setup counted as a failed refresh. It now appears when the failure has lasted for three refreshes, about two hours.

## 0.6.0 — 2026-12-27

- **Quality scale: Platinum** (Bronze before). Entity names, icons and error messages now come from the translation files in German, English, French and Italian, the tests cover more than 95 % of the code, and the whole code is typed and checked by mypy in strict mode on every push. Entity ids, attributes and settings stay as they are.
- **Fixed: the closing time of the next draw was wrong outside the Swiss time zone.** *Next Draw* took the Swiss closing time as local time of your Home Assistant. In Switzerland nothing changes.
- **Fixed: the repair notice stayed after the game was deleted** if swisslos.ch had never answered since the start.
- **The Replay number and the 2nd Chance numbers are disabled by default** when a game is newly added; the numbers sensor and the card show both. Sensors you already have stay enabled.
- **Entity names:** they stay the same words. If you renamed an entity yourself, Home Assistant 2026.11 and newer may now show the game in front of your name, and versions before 2026.10 show the game in front of every name.
- When a game cannot be set up, the entry now says why in your language.

## 0.5.9 — 2026-12-27

- **Fixed: the last tickets could not be removed by emptying the field.** Home Assistant leaves an emptied field out of the answer, and the dialog put the old text back.

## 0.5.8 — 2026-12-22

- **Fixed: a win in the draw right after a winning one was not announced**, neither by the trigger *A ticket has won* nor by the blueprint.
- **Fixed in the blueprint: the same win was announced again after every outage of swisslos.ch.** Import the blueprint again; it now needs Home Assistant 2026.10 or newer.
- **Fixed: the diagnostics download contained the numbers of your tickets.** If you attached such a file to a public issue, you may want to remove it.

## 0.5.7 — 2026-12-15

- **README rewritten.** Short highlights at the top, the features as chapters of their own before the installation, then automations and troubleshooting. All links are full links, so they also work where the README is shown outside GitHub.
- New screenshots.
- Nothing changes in how the integration works.

## 0.5.6 — 2026-11-30

- **The card updates itself.** The card file is now served so that the browser asks Home Assistant on every page load whether it has changed, and gets a short "not modified" until an update of the integration brings a new one. A new card version so arrives on its own, without a hard reload. The resource URL needs no `?v=…`; existing resource entries keep working.

## 0.5.5 — 2026-11-25

- **Fixed: no results since Swisslos rebuilt its website.** The block with the latest draw of all three games is gone from the page footer, so every refresh failed with *swisslos.ch page not understood* and the entities were unavailable. The integration now reads each game's own winning-numbers page: numbers, prize tables, extra games and jackpots from the results on the page, the closing time of the next draw from the page header.
- **One request per hour and game** instead of one for all three; only the games you added are asked for.
- The repair notice said the entities keep their last values while the page cannot be read. They are unavailable, and the notice says so now.
- Tests for the parser against the three pages as published.

## 0.5.4 — 2026-11-23

- **Fixed: a draw published during an outage did not fire the triggers.** While Swisslos cannot be reached the entities are unavailable, and Home Assistant ignores every change out of "unavailable". A new draw, or a win, that appeared when the data came back did not fire *Draw published* and *Ticket won*. Both triggers now compare with the state before the outage; a draw that only reappears does not fire again.
- Tests for the triggers with real automations.

## 0.5.3 — 2026-11-09

- **Listed in the Marketplace default catalog.** The README now leads with the Marketplace/HACS search and keeps the custom-repository steps as a fallback, as suggested by @frenck in the HACS review (hacs/default #13449).

## 0.5.2 — 2026-11-09

- **Card hardening.** The card escapes every attribute value it renders: the badge class of the bonus balls, the bonus kind (only `lucky`, `stars` and `dream` are accepted) and the match counts of a ticket, which are coerced to numbers. Found in the HACS review by @frenck (hacs/default #13449).
- **Version on the service card.** The integration's version now appears on its service card under Settings → Devices & services, where the entities are listed.

## 0.5.1 — 2026-11-08

- **Maintenance.** The integration now keeps its per-entry data in the config entry's runtime data, as the Home Assistant quality scale asks, and declares the **bronze** tier in its manifest. The README gained a removal section. A test suite (ticket parser, draw evaluation, config flow) runs on every push. No change to entities or configuration.

## 0.5.0 — 2026-11-08

- **New: repair notices.** A notice under **Settings → Repairs** when swisslos.ch has not answered for three refreshes in a row, and another when the results page could not be read three times in a row, which means the page changed and the integration needs an update. Both clear themselves with the next successful refresh. In all four languages.

## 0.4.1 — 2026-11-06

- **Fixed: the diagnostics download could contain private values.** The entry's unique id went out unredacted: depending on the integration it holds the coordinates of the entry or, for a VKF entry of Swiss Hail Protection, the device serial. The text of the last error could also repeat a request URL. The unique id, the entry title and the entry's name and location fields are now redacted, and only the type of the last error is reported. If you have shared a diagnostics file from the previous version, consider it exposed.

## 0.4.0 — 2026-11-06

- **New: diagnostics download.** The entry menu under **Settings → Devices & services** offers *Download diagnostics*: the entry's configuration, what was last fetched and the current state of its entities, with coordinates, credentials and other personal values redacted and long lists cut. Attach it to an issue report.

## 0.3.0 — 2026-11-06

- **New: triggers and conditions in the automation editor** (Home Assistant 2026.10 / 2026.11 or newer). *A ticket has won*, *A draw was published* and *Jackpot crossed a threshold* (an amount in CHF or a CHF entity) appear in the trigger list, *A ticket has won* and *No ticket has won* in the condition list, in all four languages. Each targets the integration's own entities; the usual *for* and behaviour options apply. On older versions the entries are simply not offered.
- **New: a blueprint, *notify on a winning ticket*.** One-click import from the README: picks the win sensors of your games and your phone, and sends game, draw date and every winning ticket with rank and prize; an action field takes your own steps with the text as `{{ message }}`.

## 0.2.0 — 2026-11-06

- **New: a dashboard strategy.** The card file now also registers `custom:swiss-lottery`, a recipe Home Assistant renders in the browser: one section per game with the Swiss Lottery card, the win sensor and the closing time of the next draw, generated live from your config entries — nothing is written into your dashboard configuration. The resource you registered for the card is all it needs. Pick *Swiss Lottery* under **Settings → Dashboards → + Add dashboard**, or fill a single view of your own dashboard with it; `title` and `max_columns` can be set under `strategy:`. The README has the details.

## 0.1.1 — 2026-11-05

- The results page is parsed in a worker thread instead of on the event loop (it is about 90 KB of HTML).
- A ticket line that cannot be used is reported in the log by its line number only, without the numbers on it.
- Removed an unreachable error text; the setup and options forms are otherwise unchanged.

## 0.1.0 — 2026-11-05

- **First release.** Swiss Lotto, EuroMillions and EuroDreams: the latest draw (numbers, lucky number / stars / dream number, Replay, Joker, Super-Star, 2nd Chance), the published prize ranks, the jackpot of the next draw and its closing time – read once an hour from the results page Swisslos publishes, one request for all three games.
- **Your tickets:** up to ten per game, entered when adding the game or later under *Configure*. One sensor per ticket with the matched numbers, the prize rank and the published prize, and a *Win* binary sensor per game for notifications.
- **Bundled dashboard card** `custom:swiss-lottery-card` with a visual editor: drawn balls, extra games, jackpot and next draw, your tickets with hits highlighted, optionally the prize table.
- Entity names in German, English, French and Italian.
