![Swiss Lottery](readme_header.png)

# Swiss Lottery (Swisslos)

[![marketplace_badge](https://img.shields.io/badge/Marketplace-Default-41BDF5.svg)](https://hacs.xyz/docs/marketplace/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/prusuino/ha_swiss_lottery/blob/main/LICENSE)
[![Release](https://img.shields.io/github/v/release/prusuino/ha_swiss_lottery)](https://github.com/prusuino/ha_swiss_lottery/releases)
[![Validate](https://github.com/prusuino/ha_swiss_lottery/actions/workflows/validate.yml/badge.svg)](https://github.com/prusuino/ha_swiss_lottery/actions/workflows/validate.yml)
[![Tests](https://github.com/prusuino/ha_swiss_lottery/actions/workflows/tests.yml/badge.svg)](https://github.com/prusuino/ha_swiss_lottery/actions/workflows/tests.yml)
[![Home Assistant](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fprusuino%2Fha_swiss_lottery%2Fmain%2Fhacs.json&query=%24.homeassistant&label=Home%20Assistant&suffix=%2B&color=41BDF5)](https://www.home-assistant.io/)
[![Quality scale](https://img.shields.io/badge/Quality%20Scale-Platinum-e5e4e2.svg)](https://developers.home-assistant.io/docs/core/integration-quality-scale/)
[![Downloads](https://img.shields.io/github/downloads/prusuino/ha_swiss_lottery/total?label=Downloads&color=brightgreen)](https://github.com/prusuino/ha_swiss_lottery/releases)
<a href="https://www.buymeacoffee.com/prusuino"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="20"></a>

A Home Assistant custom integration for the Swiss lottery games run by **Swisslos**: the winning numbers of the latest **Swiss Lotto**, **EuroMillions** and **EuroDreams** draw, the extra games (Joker, Super-Star, 2nd Chance, Replay), the jackpot and the next draw – and a check of **your own tickets** against every draw, with a bundled dashboard card that shows the drawn balls and highlights your hits.

Did my numbers come up on Wednesday? How big is Saturday's jackpot? Did ticket 2 win anything? That's what this integration answers, right on your dashboard – and a binary sensor that switches on when a ticket wins lets an automation tell you.

## Highlights

- **Your tickets, checked for you**: matched numbers, prize rank and prize per ticket, and a binary sensor that switches on at a win
- **Three games**: Swiss Lotto, EuroMillions and EuroDreams with the drawn numbers, the extra games, the jackpot and the next draw
- **Tickets stay at home**: stored with the config entry and compared locally
- **A card with the balls**: the drawn numbers with your hits highlighted, a visual editor and a dashboard strategy
- **Built for the automation editor**: triggers, conditions and a blueprint that tells you about a win, no templates needed
- **One request per hour and game**: only the games you added are asked for
- **Unavailable rather than wrong**: if the results page changes, the entities go unavailable and a repair notice appears

![The Swiss Lottery card for the three games: drawn balls with the lucky number, stars and dream number in colour, Joker, Replay and 2nd Chance, jackpot and next draw, two tickets each with the matched numbers highlighted and the prize of a winning ticket, and the prize table of the Swiss Lotto draw](docs/card-example.png)

[![Open in Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=prusuino&repository=ha_swiss_lottery&category=integration)

Setup takes a minute: pick the game and type your tickets, one per line. Names are in German, English, French and Italian, and a diagnostics download is included.

## Background

Swisslos publishes the result of every draw on [swisslos.ch](https://www.swisslos.ch). There is no feed or API, so the integration reads the published results page of each game you added once an hour and turns it into entities. The page is parsed with the standard library; should Swisslos change its page layout, the entities become unavailable rather than showing something wrong, and the integration gets an update.

Your tickets never leave your instance: they are stored with the config entry and compared with the published numbers locally.

## What it provides

Add the integration once per game. Each game becomes a device with these entities (`<game>` is `swisslotto`, `euromillions` or `eurodreams`):

| Entity | Description |
|---|---|
| `sensor.swiss_lottery_<game>_numbers` | The drawn main numbers, e.g. `12, 26, 29, 30, 39, 42`. Its attributes carry the whole draw – date, bonus numbers, Replay / Joker / Super-Star / 2nd Chance, jackpot, next draw, the prize ranks and the result of every ticket – which is what the bundled card reads. |
| `sensor.swiss_lottery_<game>_bonus` | Lucky number (Swiss Lotto), the two stars (EuroMillions) or the dream number (EuroDreams). |
| `sensor.swiss_lottery_<game>_draw_date` | Date of the draw the numbers belong to. |
| `sensor.swiss_lottery_<game>_next_draw` | Closing time of the next draw (timestamp): tickets must be in before it. |
| `sensor.swiss_lottery_<game>_jackpot` | Jackpot of the next draw in CHF, as published (Swiss Lotto, EuroMillions). The Joker / Super-Star jackpot is an attribute. |
| `sensor.swiss_lottery_<game>_extra_game` | The drawn Joker number (Swiss Lotto) or Super-Star code (EuroMillions), with that game's prize ranks as attributes. |
| `sensor.swiss_lottery_swisslotto_replay` | The Replay number of the Swiss Lotto draw. Disabled by default on new installations (the numbers sensor and the card show it too); enable it on the device page if you want it. |
| `sensor.swiss_lottery_euromillions_second_chance` | The five 2nd Chance numbers of the EuroMillions draw. Disabled by default on new installations (the numbers sensor and the card show them too); enable it on the device page if you want it. |
| `sensor.swiss_lottery_<game>_ticket_<n>` | One per configured ticket: the number of main numbers matched in the latest draw. Attributes: the matched numbers, matched bonus numbers, the prize rank (e.g. `5+1`), the prize and whether the ticket won. |
| `binary_sensor.swiss_lottery_<game>_win` | On when at least one of your tickets won in the latest draw; the winning tickets with rank and prize are attributes. Trigger a notification on it. |

These are the ids suggested when the entities are first created; rename them in the entity settings if you like. Entity names follow your Home Assistant language (German, English, French, Italian).

The results are refreshed once an hour. Draws take place in the evening – Swiss Lotto on Wednesday and Saturday, EuroMillions on Tuesday and Friday, EuroDreams on Monday and Thursday – and Swisslos publishes them within the hour, so a ticket is checked at the latest about two hours after the draw.

## Automations

### Blueprint: notify on a winning ticket

The repository ships a blueprint that sends a notification to your phone when one of your tickets wins: the game, the draw date and, for every winning ticket, its number, prize rank and prize. Import it once, then create an automation from it and pick the win sensors of your games and your phone:

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fprusuino%2Fha_swiss_lottery%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Flottery_win_notification.yaml)

The blueprint needs Home Assistant 2026.10 or newer. An action field takes your own steps, a text-to-speech announcement for instance; the notification text is available there as `{{ message }}`.

### Triggers and conditions in the automation editor

On Home Assistant 2026.10 or newer the integration adds its own entries to the automation editor:

| Trigger | Fires when |
|---|---|
| **A ticket has won** | the latest draw of a game pays out on at least one of your tickets – also when the draw before it did |
| **A draw was published** | the draw date of a game changes – Swisslos has published a new draw |
| **Jackpot crossed a threshold** | the jackpot of the next draw crosses an amount you set in CHF (or the value of a CHF entity) |

**After an outage.** Home Assistant ignores a change that comes out of "unavailable", which is what an entity shows while Swisslos cannot be reached. These triggers compare with the state before the outage instead: what began in the meantime still fires, and what was already there does not fire a second time; a draw that only reappears does not count as a new one.

On 2026.11 or newer there are also two conditions, **A ticket has won** and **No ticket has won**. Each entry targets the integration's own entities (pick an entity, the game's device or an area); the usual *for* duration and behaviour options apply.

```yaml
triggers:
  - trigger: swiss_lottery.jackpot_crossed_threshold
    target:
      entity_id: sensor.swiss_lottery_swisslotto_jackpot
    options:
      threshold:
        type: above
        value:
          number: 20000000
```

### Building it yourself

```yaml
automation:
  - alias: Lottery win
    triggers:
      - trigger: swiss_lottery.ticket_won
        target:
          entity_id: binary_sensor.swiss_lottery_swisslotto_win
    actions:
      - action: notify.mobile_app_phone
        data:
          title: Swiss Lotto
          message: >-
            {% set w = state_attr('binary_sensor.swiss_lottery_swisslotto_win', 'winning_tickets') %}
            Ticket {{ w[0].ticket }} won: rank {{ w[0].rank }},
            {{ w[0].prize_text if w[0].prize is none else 'CHF ' ~ w[0].prize }}
```

Before Home Assistant 2026.10 use a state trigger on the win sensor (`to: "on"`). It misses a win in the draw right after a winning one, because the sensor then stays on.

### More examples

**Remind me two hours before the next draw closes** (time trigger with an offset):

```yaml
triggers:
  - trigger: time
    at:
      entity_id: sensor.swiss_lottery_swisslotto_next_draw
      offset: "-02:00:00"
```

**Do something when a new draw is published** (the integration's own trigger, on the draw date of a game):

```yaml
triggers:
  - trigger: swiss_lottery.draw_published
    target:
      entity_id: sensor.swiss_lottery_swisslotto_draw_date
```

## Dashboard card

The integration ships a Lovelace card, **Swiss Lottery** (`custom:swiss-lottery-card`), with a visual editor: the drawn balls (bonus numbers in colour), the extra games, the jackpot and the next draw, and your tickets with the matched numbers highlighted and the prize rank next to a winning ticket. Optionally the full prize table of the draw.

The card file is served by the integration, but registering it as a Lovelace resource is left to you – the resource list is part of your dashboard configuration. It is a one-time step:

**Settings → Dashboards → ⋮ (top right) → Resources → + Add resource**

| Field | Value |
|---|---|
| URL | `/swiss_lottery_files/swiss-lottery-card.js` |
| Resource type | JavaScript module |

Then reload the page (Ctrl/Cmd+Shift+R). The *Resources* entry is only shown when **Advanced mode** is enabled in your user profile. Afterwards the card appears in the card picker as **Swiss Lottery**:

```yaml
type: custom:swiss-lottery-card
entity: sensor.swiss_lottery_swisslotto_numbers
title: Swiss Lotto      # optional
show_tickets: true      # your tickets with hits highlighted (default true)
show_jackpot: true      # jackpot and next draw (default true)
show_extra: true        # Replay / Joker / Super-Star / 2nd Chance (default true)
show_ranks: false       # the prize table of the draw (default false)
```

## Dashboard strategy

The integration ships a **dashboard strategy**: a recipe Home Assistant renders in the browser, rather than a dashboard written into your configuration. Nothing is stored, nothing is overwritten, and the result follows your setup — add a game and its section appears on the next page load; remove one and it is gone.

The integration deliberately does not create or modify any dashboard on your behalf — your dashboards stay entirely under your own control.

The strategy comes with the card: the resource registered [above](https://github.com/prusuino/ha_swiss_lottery#dashboard-card) is all it needs, there is no second file.

### Using the strategy

1. **Settings → Dashboards → + Add dashboard → New dashboard from scratch**, give it a name.
2. Open it, then **✏️ (edit) → ⋮ → Raw configuration editor**.
3. Replace the entire content with:

```yaml
strategy:
  type: custom:swiss-lottery
views: []
```

4. Save.

You get:

- a **Draws** view — one section per game, in the order Swiss Lotto, EuroMillions, EuroDreams: the Swiss Lottery card with the drawn balls, the extra games, the jackpot, the next draw and your tickets, plus the win sensor and the closing time of the next draw as tiles. The prize table is left out; add the card yourself with `show_ranks: true` if you want it.

The strategy also appears under **+ Add dashboard** as *Swiss Lottery*, which does the same thing without the raw editor.

Everything the strategy produces is a normal Home Assistant dashboard built from standard cards. If you would rather arrange things yourself, the entities above are all you need — the strategy is an offer, not a requirement.

### Adjusting the strategy

A strategy dashboard has no card editor — the layout is generated fresh on every load. You still have two ways to shape it without giving that up:

**Options.** Anything you add under `strategy:` is passed to the recipe:

```yaml
strategy:
  type: custom:swiss-lottery
  title: My title
  max_columns: 3
views: []
```

| Option | Effect |
|---|---|
| `title` | dashboard title |
| `max_columns` | column count of the generated section views |

**One view inside your own dashboard.** Instead of a separate dashboard, let the strategy fill a single view of one you already have. Open your dashboard's raw configuration editor and add a view:

```yaml
views:
  - title: Home
    # ... your own cards ...
  - title: Swiss Lottery
    strategy:
      type: custom:swiss-lottery
```

That view is regenerated like the full dashboard is, so new config entries still appear by themselves, while every other view stays yours to edit. The same options work here too.

> **Take control** (⋮ menu) turns a strategy dashboard into a static one you can edit card by card — but it is one-way: the dashboard stops following your config entries from then on. Prefer the two approaches above.

## Installation

### Home Assistant Marketplace (recommended)

1. Open **Settings → Marketplace** (Home Assistant 2026.11 or newer; on older versions open **HACS**), search for **"Swiss Lottery"** and download it — or use the button, which opens the integration directly in your Marketplace:

   [![Open in Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=prusuino&repository=ha_swiss_lottery&category=integration)

2. Restart Home Assistant.

The integration is listed in the Marketplace default catalog (formerly the HACS default store), so no custom repository is needed. If your installation does not show it yet, add `https://github.com/prusuino/ha_swiss_lottery` under **⋮ → Custom repositories** with the category *Integration* as a fallback.

### Manual

1. Copy the `custom_components/swiss_lottery` folder into your Home Assistant `config/custom_components/` directory.
2. Restart Home Assistant.

## Setup

1. Go to **Settings → Devices & Services → Add Integration** and search for **"Swiss Lottery"**.
2. Pick the game and, if you like, enter your tickets – one per line, the main numbers followed by `+` and the bonus number(s):

   | Game | Ticket format | Example |
   |---|---|---|
   | Swiss Lotto | 6 numbers (1–42) + lucky number (1–6) | `4 11 19 27 33 41 + 5` |
   | EuroMillions | 5 numbers (1–50) + 2 stars (1–12) | `3 17 24 38 46 + 2 9` |
   | EuroDreams | 6 numbers (1–40) + dream number (1–5) | `4 8 15 16 23 38 + 1` |

   Commas or dashes work as well, and without a `+` the last number(s) count as the bonus – `4,11,19,27,33,41,5` is the same Swiss Lotto ticket. Up to ten tickets per game.
3. Add the integration again for the other games. Tickets can be changed at any time under **Configure** on the integration's entry.

Replay, Joker and Super-Star are not checked automatically – their numbers are shown, and whether your Joker matches is a glance at the Joker sensor.

## Removal

1. **Settings → Devices & services → Swiss Lottery**, open the entry's menu (⋮) and choose **Delete**; repeat for every game. The entities, their history and the device go with the entry. Your tickets are stored only in the entry and vanish with it.
2. Remove the integration itself in the **Marketplace** (or HACS), then restart Home Assistant. With a manual installation, delete `custom_components/swiss_lottery` instead.

## Troubleshooting

- **The card does not appear in the card picker.** The card file has to be registered once as a dashboard resource; then reload the page. The *Resources* entry is only shown when **Advanced mode** is enabled in your user profile (see [Dashboard card](https://github.com/prusuino/ha_swiss_lottery#dashboard-card)). The dashboard strategy needs the same resource.
- **All entities of a game are "unavailable".** swisslos.ch is unreachable or has changed its results page. The entities recover with the next successful refresh; after three failed refreshes in a row a notice under **Settings → Repairs** tells which of the two it is (see [Notes](https://github.com/prusuino/ha_swiss_lottery#notes)).
- **The setup says the results page does not have the expected structure.** Swisslos has changed its page and the integration needs an update.
- **The setup refuses a ticket.** The line has the wrong number of picks for the game, the same number twice or a number outside the allowed range; a game takes up to ten tickets. The formats are in [Setup](https://github.com/prusuino/ha_swiss_lottery#setup).
- **Tonight's draw is not there yet.** The results are refreshed once an hour and Swisslos publishes a draw within the hour, so a ticket is checked at the latest about two hours after the draw.
- **My Joker matched, but the win sensor stays off.** Replay, Joker and Super-Star are not checked automatically; their numbers are shown for you to compare.
- **EuroDreams shows no jackpot.** EuroDreams has no jackpot: its top prize is an annuity (see [Notes](https://github.com/prusuino/ha_swiss_lottery#notes)).
- **The prize is not the one Swisslos pays.** A ticket's prize is the published quota of its rank for that draw, and Swisslos may correct quotas after publication. The official result is the one Swisslos publishes.
- **The triggers or conditions are not in the automation editor.** The triggers need Home Assistant 2026.10 or newer, the two conditions 2026.11 (see [Triggers and conditions](https://github.com/prusuino/ha_swiss_lottery#triggers-and-conditions-in-the-automation-editor)).
- **Something else.** Look through the entry's **Download diagnostics** file (see [Notes](https://github.com/prusuino/ha_swiss_lottery#notes)) and attach it to an [issue](https://github.com/prusuino/ha_swiss_lottery/issues).

## Quality scale

The integration declares **Platinum** on the [Home Assistant integration quality scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/). Bronze: a config flow with tests, unique ids for every entity, brand images, installation and removal instructions, a connection check before an entry is created, no duplicate entries, runtime data on the config entry. Silver on top of it: entities turn unavailable when the results cannot be read and that is logged once, entries unload cleanly, every setup and Configure parameter is documented, parallel updates are declared, and the tests cover more than 95 % of the code (the test workflow fails below that). Gold on top of that: a device per game, a diagnostics download, repair notices, entity names, icons and error messages from the translation files in German, English, French and Italian, the two rarely needed sensors disabled by default, and documentation of the data updates, use cases, examples, known limitations and troubleshooting. Platinum on top of that: no Python dependencies and Home Assistant's own web session for every request, and the whole code is typed and checked by mypy in strict mode on every push. The tier is self-assessed, as it is for every custom integration; the per-rule status is in `custom_components/swiss_lottery/quality_scale.yaml`.

## Notes

- **Repairs.** When swisslos.ch has not answered for three refreshes in a row, or when its results page could not be read three times (the page changed and the integration needs an update), a notice appears under **Settings → Repairs**; it disappears on its own with the next successful refresh.
- The jackpot shown is the amount Swisslos publishes for the next draw. EuroDreams has no jackpot (its top prize is an annuity, shown as published text).
- A ticket's prize is the published quota of its rank for that draw. Swisslos may correct quotas after publication; the official result is the one Swisslos publishes.
- If swisslos.ch is unreachable or changes its page layout, the entities become `unavailable` rather than showing stale numbers, and recover with the next successful refresh. Each game has a page of its own: if one of them cannot be read, only that game is unavailable.
- This integration is unofficial and not affiliated with, endorsed by, or supported by Swisslos. It only reads the results Swisslos publishes on its website.
- **Download diagnostics** (entry menu under **Settings → Devices & services**) gives the entry's configuration, what the integration last fetched and the current state of its entities, with your ticket numbers, coordinates, credentials and the entry's title and unique id redacted. Entity ids and names stay readable and can contain a place or stop name, so look through the file before attaching it to a public issue.

## Data source & license

Winning numbers, quotas, jackpots and draw dates are read from the published results pages of Swisslos (`https://www.swisslos.ch`) over HTTPS, once per hour and game with a request that carries nothing about you – no account, no cookies, no ticket data. Every entity sets Home Assistant's `attribution` attribute accordingly (*Source: Swisslos*). The names Swiss Lotto, EuroMillions, EuroDreams, Joker and Super-Star are trademarks of their respective owners and are used only to describe the games.

## Disclaimer

This integration is provided **as-is, without any warranty**. The numbers and quotas are read from a third-party website and may be delayed, incomplete or incorrect, and the integration may stop working if that website changes. **It is not a substitute for checking your ticket with Swisslos**: the binding result of any draw is the one Swisslos publishes and verifies, and only Swisslos decides whether a ticket wins. The author(s) accept **no responsibility or liability** for any loss, missed prize, incorrect reading or other issue arising from using this integration, whether it stops working, behaves unexpectedly, or never worked correctly for your setup in the first place.

## License

Source code: MIT – see [LICENSE](https://github.com/prusuino/ha_swiss_lottery/blob/main/LICENSE).

## Related integrations

More Home Assistant integrations from the same author:

- [Swiss Hail Protection](https://github.com/prusuino/ha_swiss_hail_protection) — Swiss hail warnings for your blinds: the official VKF hail-protection signal or the MeteoSwiss hail radar around your location
- [Swiss Waters](https://github.com/prusuino/ha_swiss_waters) — live water temperature, water level, discharge and flood danger levels of Swiss rivers and lakes
- [Swiss Public Alerts](https://github.com/prusuino/ha_swiss_public_alerts) — official Alertswiss warnings for your location
- [Swiss Earthquakes](https://github.com/prusuino/ha_swiss_earthquakes) — recent earthquakes from the Swiss Seismological Service on a map
- [Swiss Avalanche Bulletin](https://github.com/prusuino/ha_swiss_avalanche_bulletin) — SLF avalanche danger for your region
- [Swiss Electricity Price](https://github.com/prusuino/ha_swiss_electricity_price) — official ElCom electricity tariffs for your municipality
- [Swiss Solar Reference Price](https://github.com/prusuino/ha_swiss_solar_reference_price) — Swiss solar feed-in reference market price
- [Swiss Charging Stations](https://github.com/prusuino/ha_swiss_charging_stations) — real-time availability and prices of public EV charging stations in Switzerland
- [Swiss Public Transport](https://github.com/prusuino/ha_swiss_transport) — departure boards and connections for Swiss public transport
- [Swiss Parking](https://github.com/prusuino/ha_swiss_parking) — real-time parking availability in Swiss cities
- [Austrian Charging Stations](https://github.com/prusuino/ha_austrian_charging_stations) — real-time availability of public EV charging stations in Austria
- [Innoxel Master 3](https://github.com/prusuino/ha_innoxel_master3) — local control for INNOXEL building automation
- [Swiss Meteo](https://github.com/prusuino/ha_swiss_meteo) — MeteoSwiss open data: local forecast, live station values, official warnings, pollen, station history and dashboard cards
- [Swiss Solar Forecast](https://github.com/prusuino/ha_swiss_solar_forecast) — PV production forecast from the MeteoSwiss local forecast and the Sonnendach solar cadastre
- [Marstek Venus Surplus Control](https://github.com/prusuino/ha_venus_surplus_control) — runs a Marstek Venus battery from PV surplus, also next to an inverter battery
- [Swiss Shared Mobility](https://github.com/prusuino/ha_swiss_shared_mobility) — shared bikes, e-scooters and cars available near you in Switzerland
- [RD30 Digital Interface](https://github.com/prusuino/ha_rd30) — 30 contact inputs of an AK MODUL-BUS RD30 over a serial device server
- [Swiss Webcams](https://github.com/prusuino/ha_swiss_webcams) — the weather cameras of MeteoSwiss and any webcam of your own, with a card for panoramas

## Support

If you find this integration useful, you can support its development:

<a href="https://www.buymeacoffee.com/prusuino"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="41"></a>
