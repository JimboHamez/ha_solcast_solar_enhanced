# Solcast Solar Enhanced

[![hacs_badge](https://img.shields.io/badge/HACS-Default-41BDF5.svg?style=for-the-badge)](https://hacs.xyz/)
![GitHub Release](https://img.shields.io/github/v/release/JimboHamez/ha_solcast_solar_enhanced?style=for-the-badge)
[![Installs](https://img.shields.io/badge/dynamic/json?color=41BDF5&style=for-the-badge&logo=home-assistant&label=installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.solcast_solar_enhanced.total)](https://analytics.home-assistant.io/custom_integrations.json)
![GitHub License](https://img.shields.io/github/license/JimboHamez/ha_solcast_solar_enhanced?style=for-the-badge)
![GitHub commit activity](https://img.shields.io/github/commit-activity/y/JimboHamez/ha_solcast_solar_enhanced?style=for-the-badge)
![Maintenance](https://img.shields.io/maintenance/yes/2026?style=for-the-badge)
[![HA quality scale](https://img.shields.io/badge/HA%20quality%20scale-gold-CFB53B?style=for-the-badge)](#home-assistant-quality-scale)

[![Tests](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/test.yml/badge.svg)](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/test.yml)
[![Validate](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/validate.yaml/badge.svg)](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/validate.yaml)
[![hassfest](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/hassfest.yaml/badge.svg)](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/hassfest.yaml)
[![Security](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/security.yml/badge.svg)](https://github.com/JimboHamez/ha_solcast_solar_enhanced/actions/workflows/security.yml)

An adaptive forecasting layer that uses the telemetry available from your PV system to identify and compensate for site-specific differences between modelled and actual generation.

A companion to [BJReplay/ha-solcast-solar](https://github.com/BJReplay/ha-solcast-solar): it learns from your own generation history to make your Solcast forecasts more accurate — automatically, and entirely on your device.

It adds:

- **History storage** — keeps your PV, forecast, weather and battery data in a built-in SQLite file. No server, no setup.
- **Automatic panel tuning** — estimates your real panel tilt from generation data and reports it when the data can pin it down, so you can check the tilt Solcast has. Azimuth stays at your configured value, and nothing is changed in Solcast.
- **Adaptive dampening** — learns where your forecast runs high or low (shading, local conditions) and pushes a correction back to Solcast. Starts neutral and gets stronger as it gathers data.
- **Multi-site** — handles multiple rooftop arrays on one property, discovered automatically.
- **Flexible inputs** — reads energy counters (recommended) or power sensors, with auto-detection.
- **Curtailment-aware** — knows when your inverter is export-limited so curtailed output isn't mistaken for shading.

**No extra Solcast API calls** — it reads forecast data straight from the base integration.

---

## Contents

- [Why this exists](#why-this-exists)
- [What's new](#whats-new)
- [Prerequisites](#prerequisites)
  - [Base integration](#1-base-integration)
  - [Generation and export sensors](#2-generation--export-sensors)
  - [History storage](#3-history-storage)
  - [Weather and irradiance](#4-weather--irradiance-open-meteo--keyless-on-by-default)
- [Installation](#installation)
  - [HACS or Marketplace](#hacs-or-marketplace-recommended)
  - [Manual](#manual)
  - [Removing the integration](#removing-the-integration)
- [Configuration](#configuration)
  - [Step 1 — Site & System](#step-1--site--system)
  - [Step 2 — Storage](#step-2--storage)
  - [Step 3 — Weather & Irradiance](#step-3--weather--irradiance)
  - [Step 4 — Battery Storage](#step-4--battery-storage)
  - [Step 5 — PV Tuning & Dampening](#step-5--pv-tuning--dampening)
  - [Step 6 — Per-site sensor mapping](#step-6--per-site-sensor-mapping-multi-site-only)
- [How it works](#how-it-works)
  - [Granular dampening](#about-the-base-integrations-granular-dampening-setting)
  - [Solcast PV Forecast's automatic dampening](#solcast-pv-forecasts-own-automatic-dampening)
  - [Multi-site](#multi-site)
- [Sensors](#sensors)
  - [Per-site sensors](#per-site-sensors-multi-site-only)
- [Services](#services)
- [Examples](#examples)
  - [Run a heavy load when the forecast is being trusted](#run-a-heavy-load-when-the-forecast-is-being-trusted)
  - [Re-tune after you change something physical](#re-tune-after-you-change-something-physical)
  - [See what dampening is being applied right now](#see-what-dampening-is-actually-being-applied-right-now)
  - [Get told when the tuned orientation disagrees with Solcast](#get-told-when-the-tuned-orientation-disagrees-with-solcast)
  - [Turn on debug logging](#turn-on-debug-logging)
- [Troubleshooting](#troubleshooting)
- [Known limitations](#known-limitations)
- [Standalone tools](#standalone-tools)
  - [Backfill irradiance](#backfill-irradiance)
- [Roadmap](#roadmap)
- [Compatibility](#compatibility)
- [Home Assistant quality scale](#home-assistant-quality-scale)
  - [Where entities read unavailable vs unknown](#where-entities-read-unavailable-vs-unknown)
- [License](#license)

---

## Why this exists

Solcast [discontinued PV Tuning for free accounts](https://kb.solcast.com.au/pv-tuning-discontinued), so home users can no longer feed their real generation back to Solcast to sharpen forecasts.

This integration brings that back, on your own hardware. It records your actual-vs-forecast history locally and computes its own tuning and dampening — and because it also folds in local cloud cover, per-array geometry and export-limit handling, the result can be *better* than the old service, not just a replacement.

---

<a id="whats-new"></a>

## 🆕 What's new in v1.16.0

**Stable: weather that can't go stale, inputs suggested on first setup, the export limit set here honoured again, and more record-only groundwork for telling an inverter holding back apart from shading.** Tuning and dampening work as before; the one difference is that half-hours stored without irradiance during an Open-Meteo outage get it back, so they can count again. The code is v1.16.0b3 unchanged, so if you've been running the beta there's nothing new. Thanks to @guiguan for two voltage-model bugs found on a three-string inverter.

- **Weather that can't go stale.** Without an OpenWeatherMap key, a failed Open-Meteo request used to leave the last reading in place for every half-hour of the outage. It now reads as unknown, the next request that succeeds fills in any daylight half-hour of the last 48 hours stored without irradiance, and a timeout is retried once.
- **The grid export limit on [Step 5](#step-5--pv-tuning--dampening) is no longer ignored after a fresh Solcast PV Forecast install.** Solcast PV Forecast stores a site export limit of 0 until you set one there, and that 0 used to win, so tuning and dampening could no longer tell an export cap from shading. A 0 there now counts as not set. A limit above 0 there still takes precedence.
- **A repair issue when Solcast PV Forecast's automatic dampening blocks ours.** While it's on, Solcast PV Forecast refuses dampening from any other integration. The repair issue explains how to choose, and once you turn it off there this integration sends its factors at its next half-hourly update. The README also [lists the Solcast PV Forecast versions this integration is checked against](#compatibility).
- **Inputs suggested on first setup.** The Energy dashboard's solar and grid sensors, and a Fronius inverter's MPPT sensors, pre-fill [Step 1](#step-1--site--system) when you add the integration. Tariff and daily meters are traced back to the sensor they meter, or left empty. Options and Reconfigure never pre-fill.
- **Export-hold step counts (record-only).** Two optional inputs on Step 1, grid power and generation power, let each half-hour count generation steps and how many the grid absorbed, which is how an inverter following the house under an export limit looks, plus cuts, where generation fell and the grid made up the difference. Nothing reads them yet.
- **Fixed for three or more trackers and for unequal strings** ([issue #109](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/109)). The voltage model now judges every tracker, per inverter, and trains when the strings have different lengths. It used to stop at two trackers and never train on unequal strings.
- **Less work on Home Assistant's event loop.** Each half-hour's sample processing now runs in the background.
- **No deprecation warning about this integration's device on Home Assistant 2026.12.** The main device is now registered the way 2026.12 expects; the old way stops working in 2027.12. Your devices, entities and history are unchanged.
- **Docs:** [reading the history store yourself](#step-2--storage), and why off-MPP minutes show at dawn and dusk ([known limitations](#known-limitations)).

> **Coming in 1.17.0: the database compacts itself.** If your store still writes both formats (you upgraded from 1.14.0 or earlier and haven't run [`compact_database`](#services)), 1.17.0 compacts it at the restart that installs it, after the same check `compact_database` makes: the last seven days must agree in both formats. If they don't, it stays as it is and logs why. To compact now, run the `compact_database` action. After compacting, going back to 1.14.0 needs [`tools/downgrade_v2.py`](#going-back-to-an-older-version).

**Upgrading from 1.15.0?** Drop-in on Home Assistant 2026.8.0 or later; no Solcast base update is needed. Your settings, history and entities carry over. The new columns are added at start-up without a migration, and going back to 1.15.0 leaves them in place, unread. From any 1.16.0 beta nothing in the database changes.

[CHANGELOG](CHANGELOG.md#1160---2026-12-11) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0)

<details>
<summary><b>What landed in v1.16.0b3</b></summary>

**Beta: no more `DeviceInfo` deprecation warning on Home Assistant 2026.12.** One fix on top of v1.16.0b2, which is otherwise unchanged.

- **Home Assistant 2026.12 no longer logs a deprecation warning about this integration's device.** 2026.12 changed how a device's details are passed in, and warns when an integration uses the old way, as this one did when it registered its main device at start-up. The old way stops working in Home Assistant 2027.12. The device is now registered the new way, which works the same on every supported version from 2026.8. Your devices, entities and history are unchanged.

**Upgrading?** Drop-in over 1.16.0b2, 1.16.0b1 or 1.15.0 on Home Assistant 2026.8.0 or later; no Solcast base update is needed. From 1.16.0b2 or 1.16.0b1 nothing in the database changes. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](CHANGELOG.md#1160b3---2026-12-11) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0b3)

</details>

<details>
<summary><b>What landed in v1.16.0b2</b></summary>

**Beta: the export limit set here applies again when the base integration holds 0, and a repair issue tells you when Solcast PV Forecast's own automatic dampening is blocking ours.** Two changes on top of v1.16.0b1, which is otherwise unchanged.

- **The grid export limit on [Step 5](#step-5--pv-tuning--dampening) is no longer ignored after a fresh Solcast PV Forecast install.** Solcast PV Forecast stores a site export limit of 0 until you set one there, and it accepts one only together with an export sensor. That 0 used to win, so every half-hour was stored with the limit unknown, and tuning and dampening could no longer tell an export cap from shading. A 0 there now counts as not set. A limit above 0 there still takes precedence.
- **A repair issue when Solcast PV Forecast's automatic dampening blocks ours.** While it's on, Solcast PV Forecast refuses dampening from any other integration, and until now that showed only as one line in the log. A repair issue now explains it and how to choose. Turn it off there and this integration sends its factors at its next half-hourly update, not up to six hours later. Translated into all 11 languages. The README also [lists the Solcast PV Forecast versions this integration is checked against](#compatibility).

**Upgrading?** Drop-in over 1.16.0b1 or 1.15.0 on Home Assistant 2026.8.0 or later; no Solcast base update is needed. From 1.16.0b1 nothing in the database changes. From 1.15.0 the new columns are added at start-up without a migration, and going back to 1.15.0 leaves them in place, unread. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](CHANGELOG.md#1160b2---2026-12-05) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0b2)

</details>

<details>
<summary><b>What landed in v1.16.0b1</b></summary>

**Beta: missed weather filled back in, inputs suggested on first setup, and more record-only groundwork for telling an inverter holding back apart from shading.** Tuning and dampening work as before; the one difference is that half-hours stored without irradiance during an Open-Meteo outage get it back, so they can count again. Thanks to @guiguan for two voltage-model bugs found on a three-string inverter.

- **Weather that can't go stale.** Without an OpenWeatherMap key, a failed Open-Meteo request used to leave the last reading in place for every half-hour of the outage. It now reads as unknown, the next request that succeeds fills in any daylight half-hour of the last 48 hours stored without irradiance, and a timeout is retried once.
- **Inputs suggested on first setup.** The Energy dashboard's solar and grid sensors, and a Fronius inverter's MPPT sensors, pre-fill [Step 1](#step-1--site--system) when you add the integration. Tariff and daily meters are traced back to the sensor they meter, or left empty. Options and Reconfigure never pre-fill.
- **Export-hold step counts (record-only).** Two optional inputs on Step 1, grid power and generation power, let each half-hour count generation steps and how many the grid absorbed, which is how an inverter following the house under an export limit looks, plus cuts, where generation fell and the grid made up the difference. Nothing reads them yet.
- **Fixed for three or more trackers and for unequal strings** ([issue #109](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/109)). The voltage model now judges every tracker, per inverter, and trains when the strings have different lengths. It used to stop at two trackers and never train on unequal strings.
- **Less work on Home Assistant's event loop.** Each half-hour's sample processing now runs in the background.
- **Docs:** [reading the history store yourself](#step-2--storage), and why off-MPP minutes show at dawn and dusk ([known limitations](#known-limitations)).

**Upgrading?** Drop-in over 1.15.0 on Home Assistant 2026.8.0 or later; no Solcast base update is needed. The new columns are added at start-up without a migration, and going back to 1.15.0 leaves them in place, unread. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](CHANGELOG.md#1160b1---2026-12-03) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0b1)

</details>

<details>
<summary><b>What landed in v1.15.0</b></summary>

**Stable: a history database about a quarter of the size, a tidier Battery Storage step that reads your sensor correctly, and record-only groundwork for telling inverter curtailment apart from shading.** Tuning and dampening read the same values as before, so **their results don't change**. The code is `v1.15.0b3` plus one fix; if you have been running the beta, that fix is all that's new. Thanks to @BJReplay and @guiguan for testing and traces.

- **A much smaller database.** Whole-property values are stored once per half-hour, every value as a compact integer, and empty night half-hours aren't written. Once compacted, the reference store went from 4.25 MB to 0.59 MB, about 1.6 MB a year.
- **The upgrade is automatic and checked.** It backs your database up first (`solcast_solar_enhanced.db.pre-v2.bak`), copies everything in one transaction, checks the copy and rolls back on any mismatch. Until you run [`compact_database`](#services), both formats are written, so 1.14.0 can be reinstalled with its full history. See [going back to an older version](#going-back-to-an-older-version).
- **Battery Storage step:** all battery input in one place with help text, W sensors converted to kW (they were stored 1000 times too large), discharge never recorded as charge, a toggle for batteries that report charging as negative, and charge energy counters accepted.
- **Record-only curtailment groundwork:** optional grid voltage, inverter temperature and "inverter limited" sensors on [Step 1](#step-1--site--system), plus per-half-hour measures (off-MPP minutes, the export limit in force, time at the limit, cloud vs shade dips, and a learned tracker-voltage model). Nothing reads them yet.
- **Installing an older version over a newer database no longer touches it.** It is opened read-only, and a repair issue explains what happened.
- **Fixed:** clearing an optional sensor in the options or Reconfigure now sticks; and going back to 1.14.0 from a compact database, then upgrading again, no longer stops recording.

**Upgrading from 1.14.0?** Drop-in on Home Assistant 2026.8.0 or later; no Solcast base update is needed. Your settings, history and entities carry over, and the migration runs once at the first start (under half a second on the largest database tested).

[CHANGELOG](CHANGELOG.md#1150---2026-11-09) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0)

</details>

<details>
<summary><b>What landed in v1.15.0b3</b></summary>

**Beta: a history database about a quarter of the size, plus more record-only groundwork for telling inverter curtailment apart from shading.** Tuning and dampening read the same values as before, so **their results don't change**. Thanks to @BJReplay for testing the upgrade on a battery system before release.

- **A much smaller database.** History moves to a new format that stores whole-property values once per half-hour and every value as a compact integer. Once compacted, the reference store went from 4.25 MB to 0.59 MB, about 1.6 MB a year. Empty night half-hours are no longer written at all.
- **The upgrade is automatic and checked.** It backs up your database first (`solcast_solar_enhanced.db.pre-v2.bak`), copies everything in one transaction, checks the copy against the original, and rolls back on any mismatch. Until you compact, both formats are written, so 1.15.0b2 can be reinstalled with its full history.
- **[`compact_database`](#services) reclaims the space** once you're happy, after the last seven days agree in both formats. It never runs by itself. See [going back to an older version](#going-back-to-an-older-version).
- **Installing an older version over a newer database no longer touches it.** The database is opened read-only and a repair issue explains what happened.
- **More record-only measures each half-hour:** how long all arrays dipped together (cloud) or one dipped alone (shade), how long export sat at the limit, and how far each MPPT tracker's voltage sat above what it learned is normal, the signature of an inverter holding back. Nothing reads them yet.
- **Fixed:** clearing an optional sensor in the integration's options, or in Reconfigure, now sticks. It used to keep reading the sensor you'd removed.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later; no Solcast base update is needed. Your settings, history and entities carry over, and the migration runs once at the first start. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](CHANGELOG.md#1150b3---2026-11-06) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0b3)

</details>

<details>
<summary><b>What landed in v1.15.0b2</b></summary>

**Beta: groundwork for telling inverter curtailment apart from shading.** When your inverter holds its output down, whether from an export limit, a network command (DOE) or derating, the lost output can be booked as shading. This beta starts recording what each half-hour looked like at the inverter, so a later release can keep those slots out of dampening and tuning. It only records: **nothing here changes tuning or dampening yet.** Thanks to @guiguan for the 5-second trace of a real event in [issue #109](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/109) that this is built and tested on.

- **Three optional sensors on [Step 1](#step-1--site--system):** grid voltage, inverter temperature and an "inverter limited" binary sensor. Each half-hour stores the voltage maximum and median, the peak temperature, and the share of the slot the inverter reported holding back.
- **Off-MPP minutes from the MPPT sensors you already map.** Each half-hour counts the time every tracker on an inverter sat near open-circuit voltage while drawing little current, at the same moment. That's how an inverter holding back looks. Cloud, clipping and the few-second MPPT scans don't count.
- **The export limit in force** is stamped on every row.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. The new sensors are optional. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](CHANGELOG.md#1150b2---2026-10-30) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0b2)

</details>

<details>
<summary><b>What landed in v1.15.0b1</b></summary>

**Beta: a tidier Battery Storage step that reads your battery sensor correctly.** Thanks to @BJReplay for the write-up in [discussion #104](https://github.com/JimboHamez/ha_solcast_solar_enhanced/discussions/104). Battery charge is only stored and shown on the **Battery Charge 30min Average** sensor, so nothing here changes tuning or dampening.

- **All battery input is in one place.** The battery sensor moved from Step 1 to the [Battery Storage](#step-4--battery-storage) step. It keeps its value, so there is nothing to re-enter.
- **Every field explains itself**, and the raw-sensor type is labelled, in all 11 languages.
- **The pickers list only power sensors** (and energy counters for the charge-only sensor) instead of every entity.
- **Watts are converted to kW.** A W sensor was stored 1000 times too large.
- **Sensor reports charging as negative**: a new toggle for batteries with the opposite sign convention. Discharge is no longer ever recorded as charge.
- **A charge energy counter** (Wh/kWh) is accepted for the charge-only sensor.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. This is a pre-release, so HACS or the Marketplace only offers it once you turn on the integration's **Pre-release** switch.

[CHANGELOG](CHANGELOG.md#1150b1---2026-10-29) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.15.0b1)

</details>

<details>
<summary><b>What landed in v1.14.0</b></summary>

**Stable: your Solcast PV Forecast hourly dampening values are no longer reset, and an opt-in sun-position dampening mode is added for arrays behind a hard horizon.** The code is identical to `v1.14.0b2`; if you have been running the beta there is nothing new here.

- **Hourly dampening you set by hand is kept.** From 1.13.0, the first cycle reset Solcast PV Forecast's hourly dampening values to 1.0 whenever its granular dampening file was still empty, overwriting values you had tuned yourself. The reset is gone. Values already reset by 1.13.0 to 1.14.0b1 can't be brought back by this release. See [granular dampening](#about-the-base-integrations-granular-dampening-setting) for how the two sets of values interact.
- **Sun-position dampening, for a sharp horizon** (*PV Tuning & Dampening → Sun-position dampening (sharp horizon, beta)*), off by default. It builds each half-hour's factor from records taken with the sun in nearly the same place, so a shading edge that clears within a few degrees of sun is followed instead of smoothed out. Turn it on only if an array has a sharp obstruction such as a building, a roofline or a tree line: on an unshaded array it is slightly worse than the standard mode. The option keeps "beta" in its name while results from real installs come in ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)).
- **Auto dampening says what it takes over**, translated into all 11 languages.
- **Now in the HACS default catalog.** The [install steps](#hacs-or-marketplace-recommended) cover HACS and the Marketplace that replaces it from Home Assistant 2026.11. If you installed from the custom repository, you don't need to do anything.

**Upgrading from 1.13.x?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed.

[CHANGELOG](CHANGELOG.md#1140---2026-10-29) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.14.0)

</details>

<details>
<summary><b>What landed in v1.14.0b2</b></summary>

**Beta: your Solcast PV Forecast hourly dampening values are no longer reset, and the integration is now in the HACS default catalog.** The opt-in sun-position dampening from v1.14.0b1 is unchanged.

- **Hourly dampening you set by hand is kept.** From 1.13.0, the first cycle reset Solcast PV Forecast's hourly dampening values to 1.0 whenever its granular dampening file was still empty. That was meant to clear the curve older releases had pushed there, but it could not tell that curve from values you had tuned yourself, so it overwrote those too, without saying so. The reset is gone. Values already reset by 1.13.0 to 1.14.0b1 can't be brought back by this release. See [granular dampening](#about-the-base-integrations-granular-dampening-setting) for how the two sets of values interact.
- **Auto dampening says what it takes over.** Its field description now explains that it turns on Solcast PV Forecast's granular dampening and replaces each site's factors, so dampening set by hand there stops applying while it is on. Translated into all 11 languages.
- **Install from HACS without adding a repository.** The [install steps](#hacs-or-marketplace-recommended) cover HACS on Home Assistant 2026.10 and earlier, and the **Marketplace** that replaces HACS from 2026.11. If you installed from the custom repository, you don't need to do anything.
- **README corrected, with a table of contents.** It now says tuning fits tilt only, and how many records each stage needs before you see a result. It also fixes several sensor and attribute names.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. This is a beta, so HACS only offers it if you have turned on the integration's **Pre-release** switch.

[CHANGELOG](CHANGELOG.md#1140b2---2026-10-21) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.14.0b2)

</details>

<details>
<summary><b>What landed in v1.14.0b1</b></summary>

**Beta: an opt-in sun-position dampening mode for arrays behind a hard horizon.** It is off by default, and nothing changes until you switch it on. It was built for one install in particular ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91)): a single array whose morning sun is cut off by buildings and trees, where output goes from almost nothing to almost everything as the sun climbs 3–4°.

The standard dampening can't follow an edge that sharp. It matches each half hour against records taken with the sun up to about 10° higher or lower. Records from after the sun has cleared the obstruction therefore dilute the ones from behind it. It also holds the factor near 1.0, and no lower than 0.85, until it has seen enough clear-sky records. On that install it pushed 0.85 for half hours that really produce close to nothing.

- **Sun-position dampening** (*PV Tuning & Dampening → Sun-position dampening (sharp horizon, beta)*) builds each half-hour's factor from past records taken with the sun within a few degrees of the same place, in all weather, without the confidence hold-back.
- **Where history doesn't cover the sun's position yet, the standard factor is used.** At high latitudes in winter the sun drops below anything recorded so far, so the mode is never worse than the standard one there. The `sun_position_slots` attribute on the **Dampening Hours with DB Data** sensor, and on each array's **Shading** sensor, shows how many half hours the new mode is actually driving.
- **Checked against real history.** Each day's factors were rebuilt from earlier days only and compared with what the panels actually produced:
  - On the hard-horizon install, the daily total was 36% closer than with standard dampening, better on 32 of 38 days.
  - On an array with soft morning shading it was 9% closer.
  - On an unshaded array it was about 2% worse, because it chases noise the standard mode smooths out. That's why it is opt-in.

**Turn it on only if an array has a sharp obstruction**, such as a building, a roofline or a tree line that blocks the low sun. This is a beta, so HACS only offers it if you have enabled beta versions for this integration. Your settings, history and entities are unchanged.

[CHANGELOG](CHANGELOG.md#1140b1---2026-10-18) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.14.0b1)

</details>

<details>
<summary><b>What landed in v1.13.1</b></summary>

**Patch: tested against Home Assistant 2026.10.0.** Nothing changes in how the integration behaves, and the minimum stays Home Assistant 2026.8.0.

- **Ready for Home Assistant's new form validation.** Home Assistant 2026.9 replaced the library that checks setup and options forms (voluptuous) with a compatible one called probatio, and 2026.10 is the first release whose type checks require it. This integration's forms already run on probatio, because Home Assistant redirects the old library to the new one, so the only change is a type-checking note in the code. The full test suite, strict type checking and Home Assistant's own integration checks all pass on 2026.10.0.

**Upgrading from 1.13.0?** Drop-in on Home Assistant 2026.8.0 or later. Your settings, history and entities are unchanged, and no Solcast base update is needed. If you are staying on an older Home Assistant for now, 1.13.0 keeps working just as well.

[CHANGELOG](CHANGELOG.md#1131---2026-10-09) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.13.1)

</details>

<details>
<summary><b>What landed in v1.13.0</b></summary>

**Stable: dampening is sent to Solcast half-hourly instead of hourly.** The code is identical to `v1.13.0b1`; if you have been running the beta there is nothing new here.

- **Half-hourly, not hourly.** The shading correction has always been worked out for each half hour, then averaged into hourly values before being sent to Solcast. All 48 half-hourly values are now sent, so a morning that is shaded until 8:30 and in full sun after it no longer gets one in-between value for the whole hour.
- **Single-site installs are handled the same way as multi-site**: the correction goes to your Solcast site directly, and the Solcast integration's old hourly dampening settings are reset to 1.0 once on upgrade.
- **Current Hour Dampening** (diagnostic, off by default) shows the current half hour. Its `hour`, `factor_first_half` and `factor_second_half` attributes are replaced by `period_start` and `period_minutes`, so update any template that reads them.
- **Checked on a live install.** Six days on a two-array system confirmed that Solcast applied all 48 values per array, exactly as sent, including across the daylight-saving change. Expect a modest effect for now: most of the benefit arrives with sharper shading estimates in later releases.

**Upgrading from 1.12.0?** Drop-in. Your settings, history and entities are unchanged, and no Solcast base update is needed: base 4.5.2 through 4.6.1 all accept half-hourly factors.

[CHANGELOG](CHANGELOG.md#1130---2026-10-08) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.13.0)

</details>

<details>
<summary><b>What landed in v1.13.0b1</b></summary>

**Beta: dampening is sent to Solcast half-hourly instead of hourly.** The shading correction has always been worked out for each half hour, but it was then averaged into hourly values before being sent to Solcast. When shading starts or clears partway through an hour, that averaging blurred the change: a morning that is shaded until 8:30 and in full sun after it got one in-between value for the whole hour. All 48 half-hourly values are now sent, which Solcast's own forecast periods match exactly.

- **Single-site installs are now handled the same way as multi-site.** Previously a single-site install's correction went into the Solcast integration's own hourly dampening settings. It now goes to your Solcast site directly, so it gets the half-hourly resolution too. On the first run after upgrading, the old hourly settings are reset to 1.0 so they can't come back with a stale curve later. You don't need to change anything in either integration.
- **Current Hour Dampening** (diagnostic, off by default) now shows the value for the current half hour. Its name is unchanged. Its `hour`, `factor_first_half` and `factor_second_half` attributes are replaced by `period_start` and `period_minutes`, so update any template that reads them.
- **Expect a modest effect for now.** A replay of 74 days of real data found half-hourly never worse than hourly, and about 6% better in the hours where the two halves genuinely differ. The measured shading curve is still fairly smooth from one half hour to the next, so most of the benefit arrives with sharper shading estimates in later releases.

**Upgrading?** Drop-in. Your settings, history and entities are unchanged, and no Solcast base update is needed: base 4.5.2 through 4.6.1 all accept half-hourly factors. This is a beta, so HACS only offers it if you have enabled beta versions for this integration.

[CHANGELOG](CHANGELOG.md#1130b1---2026-10-02) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.13.0b1)

</details>

<details>
<summary><b>What landed in v1.12.0</b></summary>

**Requires Home Assistant 2026.8.0 or later** (was 2026.5.4). If you are on an older Home Assistant, HACS will not offer this update until you upgrade, and v1.11.1 keeps working in the meantime. This release keeps the integration current with Home Assistant's own APIs. It adds no features and changes no behaviour.

- **Array devices now link to the main integration device by device id.** Home Assistant deprecated the old identifier-based link in 2026.8, and it stops working in 2027.8. The id-based link only exists from 2026.8.0, which is what sets the new minimum.
- **Fixed ahead of Home Assistant 2026.12.** From 2026.12, Home Assistant rejects an integration that keeps a separate listener to reload itself after an options change on top of the flow's own reload. The options flow now handles its reload itself.
- **Other deprecated calls replaced**, before Home Assistant stops accepting them: leftover array devices are removed the current way, and the coordinator is given its config entry directly.

**Upgrading?** Drop-in on Home Assistant 2026.8.0 or later. Your devices, entities, history and settings are unchanged. Your Solcast base integration does not need updating: base 4.5.2 through 4.6.1 all work with this release.

[CHANGELOG](CHANGELOG.md#1120---2026-09-23) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.12.0)

</details>

<details>
<summary><b>What landed in v1.11.1</b></summary>

**Patch: multi-array systems whose Solcast integration was installed before Home Assistant 2026.4 can now reach the sites step.** If you have two or more arrays and the setup wizard has always treated your property as a single array — never showing you the per-array sites step — this is why ([discussion #65](https://github.com/JimboHamez/ha_solcast_solar_enhanced/discussions/65)).

Site discovery only recognised rooftop sensors whose entity id contained `solcast`. The base integration has never asked Home Assistant to prefix its rooftop ids with the device name, so the id is whatever the core in use at the time derived: `sensor.<site>` on cores before 2026.4, and `sensor.solcast_pv_forecast_<site>` only on 2026.4 and later. Entity ids persist, so a base added on an older core keeps the unprefixed form forever — every rooftop was dropped, discovery returned no sites, and the wizard skipped the sites step without a word. Rooftops are now identified by the integration that owns them in the entity registry, independent of what they are called.

**Who is affected:** only installs where the base Solcast integration was first set up on a core before 2026.4 *and* the property has more than one array. Everyone else was already reaching the sites step and sees no change.

**Upgrading?** Drop-in. Nothing else moves — the code is otherwise identical to v1.11.0. After updating, open **Configure** on a multi-array property and you will be offered the sites step.

</details>

<details>
<summary><b>What landed in v1.11.0</b></summary>

**Stable release of the 1.11.0 line.** The code is identical to `v1.11.0b7`; if you have been running the betas there is nothing new here. If you are upgrading from **v1.10.3**, this is what changed.

- **If you have an export limit, partial curtailment is no longer mistaken for shading** ([#86](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/86)). The curtailment check compared the limit against the *average* export over each half hour, but a limit only ever bites *instantaneously* — a slot capped for ten of its thirty minutes looked uncapped while its output had been held down, and the shortfall was pushed to Solcast as shading. Each half hour now also records the **peak** export; where it reaches the limit the record is scored neutral instead. Verified on a live 8 kW system behind a 5 kW limit. Builds forward from the day you upgrade, and the **Dampening Hours with DB Data** sensor gains an `hour_NN_export_capped` attribute so a neutral hour can be told from an unshaded one. Sites with no export limit are unaffected.
- **Your roof gets a shading map.** The new **Shading Loss (Measured)** sensor — one for the property, one per array — works out how much direct sun each array loses and from which part of the sky, reporting a compass bearing and sun elevation, and whether the shadow is the kind a simple factor can describe. **Read-only**: nothing is sent to Solcast and your dampening factors are unchanged. Below about 15° of sun it flags its result as uncertain rather than hiding it.
- **One-meter systems can complete setup.** A third topology, **"one combined meter, no per-array data"**, for systems that report everything through a single sensor and expose nothing per array — a Tesla Powerwall 3 being the clearest case ([#77](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/77)).
- **The wizard refuses the mapping that quietly turned dampening off.** Putting the same whole-system sensor on every array — previously pre-filled, one click away — doubled each array's ratio, which the "nothing above 1" clamp turned into **no dampening at all** with no warning. It is now an error naming the fix. **If you have a multi-array system, reopen Configure once and check each array points at its own sensor.**
- **An array wired across several MPPTs can select all of them** on the sites step; they are summed before apportionment.
- Per-tracker **median DC current** is now recorded alongside the median voltage (the interval minimum was useless for shading — one cloud pinned it near zero), and the whole-property DC row is no longer empty on multi-array systems.

**Upgrading from 1.10.x?** Drop-in. Existing entities keep their IDs; the database gains its columns additively on first run. The curtailment peak and the median current are forward-only, so the correction and the shading map build from the day you upgrade.

</details>

<details>
<summary><b>How the 1.11.0 line got here — the seven betas, newest first</b></summary>

<details>
<summary><b>What landed in v1.11.0b7</b></summary>

**Beta: if you have an export limit, partial curtailment is no longer mistaken for shading.** Sites with no export limit are unaffected. (`v1.11.0b6` was an unreleased test build of this same change — there is no b6 release.)

The integration checks whether your inverter was being held at the export limit, so that a half hour of curtailment isn't scored as a half hour of shade. But that check compared the limit against the **average** export over the half hour, and an export limit only ever bites **instantaneously**. A slot capped for ten of its thirty minutes averages out well under the limit and looked uncapped — while its output had been held down the whole time it was capped. The shortfall was then booked as shading and pushed to Solcast as a lower forecast, and the usual "nothing above 1" safety clamp offers no protection in that direction. Every curtailment episode has two such shoulder half-hours by construction, so a curtailing site was mis-measured at least twice a day.

Each half hour now also records the **peak** export. Where the peak reaches the limit, the interval was capped and the record contributes a neutral factor rather than a penalty it didn't earn; where it stays below, nothing changes. Tilt tuning excludes capped records on the same test. Verified on a live 8 kW system behind a 5 kW limit: the peak reads 5.00–5.03 kW on every capped half hour while the mean sat at 3.7–4.9 kW, and fifteen midday slots on an unshaded north-facing array that the old test had scored as 0.78–0.91 shading now read as the neutral 1.0 they should.

**This only accumulates going forward** — the recorder history the peak comes from is kept for about ten days, so existing rows can't be backfilled. They keep the old behaviour exactly, and the correction phases in as new data arrives. On the **Dampening Hours with DB Data** sensor, an `hour_NN_export_capped` attribute now tells you when an hour is neutral because it was capped rather than unshaded.

</details>

<details>
<summary><b>What landed in v1.11.0b5</b></summary>

**Beta: nothing changes.** This release fixes documentation and adds a test so those mistakes stop happening. The integration behaves exactly as v1.11.0b4 did — if you are already on b4, there is nothing here you need.

Two sensors were named inexactly in this README. The troubleshooting section referred to `MPPT DC Voltage` when the entity is **MPPT DC Voltage (max)**, and to `Dampening` when the entity is **Dampening Hours with DB Data**. Searching Home Assistant for either short name finds nothing, so anyone following those sections was hunting an entity that does not exist under that name. Both are corrected, and the sensor tables below are now checked against the shipped entity names by a test — a documented name no sensor answers to, or a sensor missing from the tables, fails the build.

There is also a new offline analysis tool, `tools/differential_shading_fit.py`, for anyone with **two arrays at the same tilt and azimuth**. It measures shading by comparing the two arrays against *each other* rather than against the Solcast forecast, which takes the forecast's own error out of the measurement entirely. It reads your database, prints a report, and changes nothing — no factors are affected and nothing is sent to Solcast.

</details>

<details>
<summary><b>What landed in v1.11.0b4</b></summary>

**Beta: if one meter reports your whole system, the setup wizard now has an option that fits — and it no longer lets you pick the one that quietly turned your dampening off.**

Some systems report all their solar through a single sensor and expose nothing per array. A **Tesla Powerwall 3** is the clearest case: Tesla removed per-string data from every consumer API, local and cloud. The wizard offered two ways to describe a multi-array property and that was neither of them, so those setups simply could not get past the per-array page ([#77](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/77)).

There is now a third option — **"one combined meter, no per-array data"** — which asks for nothing else and tracks your property as a single system.

**You lose less than that sounds like.** Dampening is worked out *per hour*, so if you have an east-facing array and a west-facing one, the east array is most of your morning total and the west array is most of your afternoon. A morning shading loss still lands in the morning hours of the correction. What a single meter genuinely can't give you is the per-array sensors and per-array tilt tuning — per-array output cannot be recovered from one summed reading, and splitting it by forecast share only relabels the property-wide figure without adding anything.

**The more important half of this release is what it stops you doing.** Faced with no fitting option, the natural move was to pick "each array has its own generation sensor" and put the same whole-system sensor on every array — and that field came *pre-filled* with it, so it took one click. Every array then recorded the whole property's output. Each array's measured-vs-forecast ratio came out roughly double, and because a factor above 1 is clamped back to 1, the result was **no dampening at all** — on a Solcast install that the per-array push had already switched into per-site mode. Nothing warned you.

That is now a clear error explaining the fix, and the field is no longer pre-filled where the suggestion was the mistake. If you have a multi-array system, it is worth reopening **Configure** to check that each array points at its own sensor.

</details>

<details>
<summary><b>What landed in v1.11.0b3</b></summary>

**Beta: your roof now gets a shading map — which direction the sun has to come from, and how low it has to be, before something gets in the way.**

Until now the integration measured shading by asking "how much less than forecast does this hour usually produce?". That question is asked in the wrong units. Shading depends on **where the sun is**, but an hour of the clock means a different sun position in July than it does in December, so a real morning shadow gets averaged away across the season. On the reference system the measured morning loss was 30–59% while the correction actually applied was 0–3%.

The new **Shading Loss (Measured)** sensor asks the right question instead. Using the irradiance and output already in your database, it works out how much of the direct sun each array is losing, and from which part of the sky — reporting a compass bearing and a sun elevation. You get one for the property and one for each array.

It also reports **what kind of shadow it is**, using the per-tracker DC figures collected since b2. A shadow lying evenly across the panels drops the current while the voltage holds steady, and loses power in proportion to the area covered. One that triggers the panels' bypass diodes drops the voltage too, and does not behave proportionally at all. Only the first kind can be described by a simple correction factor, so the sensor tells you which you have.

**This is read-only.** Nothing here is sent to Solcast, and your dampening factors are exactly as they were. It is a diagnostic — the aim is that you can see what your roof is doing before anything acts on it.

Two honest limits, both reported rather than hidden. Below about 15° of sun elevation the method cannot cleanly separate "the sun is blocked" from "the sky is blocked", so results down there are flagged as uncertain. And shading that dims *every* array on the property equally is invisible to it — there is nothing left to compare against.

</details>

<details>
<summary><b>What landed in v1.11.0b2</b></summary>

**Beta: the integration now records the DC current your trackers actually held, not just their worst instant.** This is a data-collection release. Nothing reads the new figures yet, and your tuning, dampening and the factors pushed to Solcast are unchanged.

Each half hour, the per-MPPT capture already stored the *lowest* current seen in the slot — deliberately, because the lowest point is what reveals an inverter being throttled. That same number is useless for measuring shade: a single cloud crossing the sun for ten seconds drags the whole half hour down to near zero, and it does that worst at low sun, which is exactly when shading matters. On a live 74-day database it left **56 of 67 mornings with no usable 8am reading**.

Alongside it there is now a **median** current — the value the tracker held for most of the slot — matching the median voltage already recorded. The pair is what tells the two kinds of shade apart: current down with the voltage steady is a shadow lying evenly across the panels, while a voltage that drops with it means the panel's bypass diodes have kicked in. That distinction decides whether shading can be modelled at all, so it is worth collecting properly.

**This only accumulates going forward** — a lowest reading can't be turned back into a typical one after the event — so the sooner it is running, the more of this spring it captures.

**Also fixed: the whole-property DC row was empty on multi-array systems.** If you have more than one array and mapped each one's trackers on the sites step, the property-wide DC figures had been recorded once at setup and then stayed at zero, while the per-array rows filled up normally. The **MPPT DC Voltage (max)** sensor hid this — the headline number it shows was already drawn from the per-array trackers, so it looked fine. Its per-tracker attributes will go from zero to real values.

</details>

<details>
<summary><b>What landed in v1.11.0b1</b></summary>

**Beta: an array's DC share can now be measured across several MPPTs.** On the multi-site step, the per-array **DC/MPPT sensor(s)** field is a multi-entity picker — if one Solcast site is wired across more than one tracker, select all of that array's trackers and they are summed before the shared inverter's AC output is split between arrays.

This is for the common grouping where the number of MPPTs doesn't match the number of Solcast sites: four trackers at two pairs of similar angles, entered in Solcast as two sites. Previously each array's DC share accepted a single entity, so that layout needed a template sensor per array to sum the pair first. Reported from the community by a Sigenergy owner in exactly that position.

Summing is **exact, not an approximation** — only the *ratio* between arrays is ever used, so the units and scale cancel.

**Nothing to reconfigure.** Existing setups keep working untouched; re-saving the sites step migrates them to the new form.

</details>

</details>

<details>
<summary><b>What landed in v1.10.3</b></summary>

**Patch: adaptive dampening was measuring your shading correctly, then throwing almost all of it away.** If your shading sensor showed a real, consistent morning or evening loss but the factors pushed to Solcast sat within a couple of percent of "no correction at all", this is why.

The correction is blended toward a neutral 1.0 by a confidence weight, α, that grows as usable history accumulates. Two separate defects were holding α down:

- **Confidence fell as history grew.** The "average quality" term that sets the confidence bar divided by a plain record count, so every record far away in *solar position* — a different time of day entirely — dragged it down while contributing nothing. The more data you collected, the higher the bar climbed. It now measures what its name says: how clear the skies were in the records that actually inform each half-hour.
- **The seasonal window was permanently half-empty.** It looked ±14 days either side of today, but "after today" can only be filled by *last* year — so on a first-year install half the window never existed. It now reaches 28 days back and 14 forward, putting the span where data can actually be.

Also fixed, and not previously reported: **the seasonal window couldn't cross New Year.** It scored 29 December as 355 days away from a 5 January target instead of 7, so every install silently lost the immediately preceding week over the turn of the year.

On a live two-array system with genuine morning shading, the shaded array's 08:00 factor moved from `0.974` to `0.644` — against a measured ratio of `0.52`. **The measured ratio did not change at all**; only how much of it reached Solcast. Expect your dampening curve to deepen, and to deepen sooner on a new install.

The window width was chosen on measured accuracy rather than intuition: 28 days minimised the error of the pushed factor against the freshest available truth on both arrays, and the error changes sign by 45 days, so it is a real optimum rather than "more is better".

</details>

<details>
<summary><b>What landed in v1.10.2</b></summary>

**Patch: *Base Integration Status* read `not_detected` on Solcast PV Forecast 4.6.0 and 4.6.1.** The base integration stopped publishing itself to the place we looked, so a perfectly healthy install was reported as missing. ([#64](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/64) — thanks to **@frankie-boy-hgv** for the report and **@chess-m** for tracking down the cause and testing a fix.)

**The sensor was the only thing affected** — history collection, tuning and dampening all read the base integration by other paths and kept working throughout, which is why the database kept growing while the sensor said otherwise.

We now detect the base by its config entry rather than by an internal dictionary it no longer uses, so the check survives that kind of change. It's also honest in the other direction: if the base integration is installed but its entry has genuinely failed to load, the sensor says `not_detected` instead of being fooled by the placeholder actions the base leaves registered when it isn't running.

</details>

<details>
<summary><b>What landed in v1.10.1</b></summary>

**Patch: the inverter-clipping filter never fired.** If your inverter clips at midday — very common on a DC-oversized array — those saturated records were staying in the dataset with both measured output and forecast pinned at the ceiling, which pulls the shading ratio toward 1.0 in the most valuable hours of the day. Exactly what the filter exists to prevent.

Three things were wrong, all one root cause. The **System capacity** field was labelled *"kW DC"* while its only job is an **AC** threshold, so following the label set the ceiling 10–35% out of reach. Solcast's own site data settles it — `capacity` is the inverter nameplate (AC) rating, `capacity_dc` the panel rating — so capacity is now **read from Solcast automatically**, with the field relabelled and kept as a fallback. And per-array dampening was clipping at the *whole property's* capacity, which killed the filter per-array even on systems with no DC oversizing at all.

If your stored value still looks like a DC figure, you'll get a repair notice naming both numbers. **Expect your dampening curve to change around midday** — that's the filter working for the first time. ([#59](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/59))

</details>

<details>
<summary><b>What landed in v1.10.0</b></summary>

**The big one is dampening accuracy: two separate bugs were quietly throwing away the shading this integration had correctly measured.** Both are fixed, and both were confirmed against live generation data rather than argued from theory. If you have an array with real shading, this release is the one where the correction starts landing at its true size.

- **Shading was being measured against the integration's own corrections** ([issue #50](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/50)). The forecast it compared your output against had already been dampened by the factors it pushed last cycle — so each round it marked its own homework and drifted toward "no shading here". The maths settles on the **square root** of the true ratio: an array genuinely making 50% of forecast parks at a 0.71 factor instead of 0.50, while looking perfectly converged. Measured on a live dual-array install on 31 July, the contaminated comparison overstated the shaded array's performance by **7.25%**, and would have left roughly **20 percentage points of real shading permanently unapplied** once confidence matured. The ratio is now anchored to the base integration's pre-dampening forecast.
- **One bad Solcast poll could cancel a whole hour of shading** ([issue #52](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/52)). Your base integration polls Solcast about nine times a day, and now and then a poll re-forecasts a clear afternoon as cloudy — forecast drops to ~1 kW while your array cheerfully makes 3–4 kW. That single record entered the average as a ratio of 4.0 and dragged the hour above 1.0; since dampening can only *reduce* a forecast, the result was clamped to **zero dampening**, discarding what every honest record had measured.
- **Clear-sky days are now identified by measured irradiance**, not the weather model's cloud field — which runs biased high and false-overcasts precisely the clear days a shading measurement depends on.
- **The tuner now says "I don't know" instead of guessing.** Roof tilt turns out to be nearly indistinguishable from a change in fitted capacity, so on real arrays the "best" tilt is often decided by noise — one live install wandered between 7.8° and 30° across ten days against a configured 24.75°. **Tuned Tilt** now reports no value when the fit can't support one, with the reason in its attributes.
- **Every array is its own device**, with its own card carrying PV Power, Shading, Tuned Tilt, Azimuth, Tuning RMSE and a **Current Hour Dampening** sensor showing the exact factor in effect right now.
- **Non-English Home Assistant installs get their forecast data at all** ([issue #41](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/41)) — the English-only lookup used to find nothing and zero every forecast column.

**Upgrading from 1.9.x?** Drop-in. Your existing entities keep their IDs. One caveat: the undampened forecast can't be backfilled (the base integration only keeps ~28 days of it), so your existing history keeps using the old comparison and ages out over a fortnight.

</details>

<details>
<summary><b>Also in the 1.10.0 line — quality-scale housekeeping (Gold)</b></summary>

Nothing here changes how your forecast gets corrected. This brings the integration in line with Home Assistant's [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/checklist), clearing every applicable **Bronze, Silver and Gold** rule.

Ten things you'll actually notice:

- **You can download diagnostics.** **⋮ → Download diagnostics** on the integration page now produces one file with the effective configuration, the last collector readings, the full half-hour dampening curve, the tuning fit and the store's coverage. Previously, answering "why is it doing that?" meant screenshotting a dozen entity attributes. Your OpenWeatherMap key and your site coordinates are redacted, so it's safe to attach to an issue.
- **There's now a Reconfigure option.** The full setup wizard can be re-run against your existing entry from the integration's menu, prefilled with what you have configured today. The options flow already covered the same ground; Reconfigure is what Home Assistant's UI now steers people to, and it writes both halves of the config so a value you enter can't be shadowed by an older options value.
- **Devices for arrays you stop measuring are cleaned up.** Removing an array in the sites step used to leave an empty device card behind that you couldn't get rid of. It's now removed on reload, and any array device we no longer own can be deleted by hand from its device page.
- **The README gained Examples, Troubleshooting and Known limitations sections** — ready-to-paste automations, a symptom-to-cause table for the things that actually go wrong (dampening that appears to do nothing, a Tuned Tilt reading *unknown*, per-site sensors sitting at zero), and a plain list of what this integration cannot do and why.

- **Every sensor name is now translated.** Fourteen sensors — Forecast Now/Today, Tuned Panel Tilt/Azimuth, Tuning RMSE, Database Records, MPPT DC Voltage, Dampening Hours with DB Data, Weather Temperature, Cloud Cover, the three 30-min averages and Base Integration Status — were still English-only in all 11 shipped locales, while the rest of the sensors were translated. They now follow your Home Assistant language like everything else.
- **Your OpenWeatherMap key is tested before it's saved.** Enabling OWM in the setup wizard now probes the API with the key you typed. A rejected key, an unreachable service or a blank key each stop you on the step with a specific message, instead of being accepted and then failing quietly on every fetch afterwards. (A brand-new OpenWeatherMap key can take a couple of hours to activate, so it may legitimately be rejected at first.) Open-Meteo is keyless and the database is a local file, so neither needs testing.
- **The three actions now tell you when they can't run — and when they didn't work.** `run_pv_tuning`, `run_dampening_update` and `fetch_weather` previously did nothing at all — silently — if the integration wasn't loaded, and a failure *inside* one was written to the log and otherwise swallowed, so the action reported success. Both now raise an error you can see. They're also registered at Home Assistant startup rather than when the integration loads, so automations that reference them keep validating even while it's disabled.
- **`fetch_weather` now actually refreshes Open-Meteo.** It only ever refreshed OpenWeatherMap — so on a default install, where Open-Meteo is the keyless source and OWM isn't configured, calling it did nothing whatsoever and still reported success. It now refreshes whichever sources you have enabled, and tells you if you've enabled none.
- **Sensors that have lost their data source now read *unavailable* rather than sitting blank.** *Weather Temperature* and *Cloud Cover* when no weather source is enabled or a fetch comes back empty; *MPPT DC Voltage (max)* when no per-string DC sensors are configured. A blank value can't be told apart from a genuine zero at a glance — *unavailable* can. See [the note in the quality-scale section](#where-entities-read-unavailable-vs-unknown) for where this deliberately does *not* apply.
- **The README documents how to remove the integration** — including the two things deliberately left behind, and why: your history database (so reinstalling resumes instead of restarting the multi-week data build) and any dampening factors already pushed to Solcast.

> **One caveat, if you run Home Assistant in a language other than English.** Translated entity names mean Home Assistant builds entity IDs from the *translated* name. That only applies to entities being registered for the first time, so upgrading changes nothing — but a **fresh** install in a non-English language will get localized entity IDs rather than the English ones listed in the Sensors table below. Check the IDs in the UI before writing automations against them. This is the same mechanism behind the issue #41 fix, and it's inherent to naming entities the way Home Assistant asks.

</details>

<details>
<summary><b>How the 1.10.0 line got here — the ten betas, newest first</b></summary>

> **v1.10.0b9 — PV tuning now says "I don't know" instead of guessing your roof tilt.** The tuner searches for the tilt that best explains your clear-sky generation, but on many real roofs that search has no meaningful answer and it was reporting one anyway. Changing tilt turns out to be almost the same as changing the fitted capacity scale (only ~1–2% different across the whole plausible range), which the fit cancels out — so once your data is noisier than that, and real winter arrays are by a long way, the "best" tilt is decided by whichever records happened to arrive rather than by your roof. On one real install the tuned tilt wandered between 7.8° and 30° across ten days against a configured 24.75°, then drifted down to 2°. Not one of those numbers meant anything.

> The tuner now checks whether the answer is actually supported by the data, and the **Tuned Tilt** sensors report no value when it isn't — with the reason and the fit error in the attributes, plus the value it would have reported. (The b9 notes described this as *unavailable*; the state is in fact *unknown*, deliberately, because Home Assistant hides the attributes of an unavailable entity and the attributes are the whole point here.) The **orientation warning** added in b8 is silenced in that case too: it exists to tell you your Solcast tilt looks wrong, and it shouldn't say that on the strength of a number we know is noise. If your fit *is* good, nothing changes. **Honest limitation:** this catches "can't tell", not "confidently wrong" — an array with heavy morning shading can produce a tight fit at a badly wrong tilt, and that still gets through. Treat a reported tilt as a hint and check the Tuning RMSE before acting on it.

> **v1.10.0b8 — you can now watch the dampening factor that's actually in effect right now.** Until now the only way to see what dampening was being applied was to dig through the per-hour attributes on the *Dampening Hours with DB Data* sensor, and per-array there was nothing at all beyond a whole-day average. This beta adds a **Current Hour Dampening** sensor — property-wide, plus one per array — carrying the exact factor pushed to Solcast for the current local hour. Because it's a sensor state rather than an attribute it gets recorder history, so you can graph the dampening curve against your measured output over the day.

> These are **disabled by default**: they're a development and diagnostic aid, not something a normal install needs. Enable them from the integration's entity list if you want them. One thing worth knowing when reading one: a factor near `1.0` only means "no shading measured" when the `alpha` attribute is high. At low alpha it means "not enough records yet", and the state alone can't tell you which.

> **Also in b8: the orientation check no longer switches dampening off.** If PV tuning settled on a tilt that disagreed with your Solcast site by more than 15°, this integration used to hold that array's dampening flat at `1.0` until you fixed it. That turned out to be the wrong trade. The check's trigger is the tuned tilt — and tilt is often barely identifiable from real data, because changing it is only ~1–2% different from changing the fitted capacity scale, which the fit cancels out. On a real winter install the tuned tilt swung between 7.8° and 30° on noise alone, coming within **0.05°** of tripping the threshold and silently disabling a perfectly good shading correction. Suppressing a sound measurement on the strength of an unsound one is backwards, so the check is now **advisory**: you still get the repair-issue warning that your Solcast tilt may be wrong, but your dampening keeps working. The option is renamed accordingly ("Warn when tuning disagrees with Solcast orientation") and still defaults to on.

> **v1.10.0b7 — one bad Solcast forecast can no longer cancel out an hour of shading.** Your base integration polls Solcast about nine times a day, and occasionally a poll re-forecasts the afternoon as cloudy when it stays clear — the forecast drops to ~1 kW while your array happily makes 3–4 kW. That single record used to enter the shading average as a ratio of 4.0, dragging the whole hour above 1.0. Since dampening can only *reduce* a forecast, never boost it, the result got clamped to "no dampening at all" — throwing away the real shading every other record had measured. Nine honest records saying 20% shading, plus one bad poll, produced **zero** dampening.

> The shading ratio is now an **energy-weighted aggregate** rather than an average of per-slot ratios, so each record counts in proportion to how much energy it actually represents. A slot forecast at 0.2 kW can no longer shout as loudly as a slot forecast at 4 kW ([issue #52](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/52)). Nothing to configure. On real data this recovers shading that was previously being discarded — on one array, an hour that had been reading "no shading needed" actually warranted around 25%.

> **v1.10.0b6 — shading dampening no longer measures your output against its own corrections.** The shading factor is the ratio of measured output to forecast — but the forecast it read back from the base integration had *already* been dampened by the factors this companion pushed. So each cycle compared your array against a forecast it had itself lowered, and the ratio drifted toward "no shading". The maths settles at the **square root** of the true ratio: an array genuinely making 50% of forecast would converge to a 0.71 factor instead of 0.50, while looking perfectly converged. The ratio is now anchored to the base's **pre-dampening** forecast, so shading is measured against a figure this integration never touched ([issue #50](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/50)).

> The effect is small today (measured at ~0.5% on a real install) because it scales with dampening confidence — it would have grown to roughly **20 percentage points of shading never applied** as confidence matured. Nothing to configure. The corrected figure is stored per slot going forward; the base only retains ~28 days of pre-dampening history, so existing rows keep using the old denominator and are gradually replaced. The **Shading** sensor gains an `undampened_records` attribute showing how many records have the clean denominator yet.

> **v1.10.0b5 — forecast retrieval now works on non-English Home Assistant installs.** The base `solcast_solar` integration names its sensors via translation, so on a non-English HA the forecast-today entity id is localized — and the companion's hard-coded English lookup found nothing, zeroing every forecast column (so `pv_estimate` read 0 and per-site dampening/tuning was starved). The base sensor is now located by its untranslated `detailedForecast` attribute rather than its name, so it's found in any language ([issue #41](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/41)). English installs are unaffected. This release also hardens the codebase with strict type-checking enforced in CI (no behaviour change).

> **v1.10.0b4 — per-array cards gain Azimuth + Tuning RMSE, and the multi-site main card is de-cluttered.** Each array's own card now also shows its **Azimuth** (the orientation configured in Solcast, held fixed and never tuned) and a diagnostic **Tuning RMSE** (that array's fit error in kW — the trust signal for its tuned tilt). In a multi-site setup the property-wide **Tuned Panel Tilt / Azimuth / Tuning RMSE** sensors are now hidden on the main card by default, since the aggregate blends differently-oriented arrays and the meaningful values live per-array. New sensors also use localized entity names (all 11 shipped locales). Single-site installs are unchanged.

> **v1.10.0b3 — per-site dampening now uses your base integration's real per-site forecast, even across differently-oriented arrays.** The base `solcast_solar` integration publishes each site's forecast under a `detailedForecast_<resource_id>` attribute (with the resource_id's hyphens written as underscores); the companion wasn't matching that exact key, so it silently fell back to splitting the *property* forecast by capacity share — which is only valid when arrays share an orientation. It now reads the true per-site forecast where the base exposes it, so per-site shading dampening engages correctly **regardless of array azimuth**. (Installs where the base genuinely exposes no per-site detail are unaffected and keep the capacity-share fallback.)

> **v1.10.0b2 — multi-site dashboards get tidier: each array is its own Home Assistant device.** Instead of one device piling 20-plus entities onto a single card, every configured array gets **its own device and card** (nested under the main integration). Each array's card now carries these entities:

- **PV Power 30min Average** — that array's measured generation for the period (DC-share apportioned for shared-inverter setups).
- **Shading** — its measured daytime dampening factor (orientation, shading %, confidence and clear-sky basis in attributes).
- **Tuned Tilt** — its optimised tilt, promoted from an attribute to a first-class sensor (fit quality + configured tilt in attributes).
- **Azimuth** *(new in b4)* — its orientation as configured in Solcast (held fixed, never tuned), shown alongside the tuned tilt.
- **Tuning RMSE** *(new in b4, diagnostic)* — that array's tuning fit error (kW); the trust signal for its tuned tilt (lower = tighter fit). In the device's Diagnostic section.

In a multi-site setup the property-wide **Tuned Panel Tilt / Azimuth / Tuning RMSE** sensors are hidden on the main card by default — the aggregate blends differently-oriented arrays, so the meaningful values now live on each array's own card. (Single-site installs are unchanged: there the aggregate *is* the one site, so those stay on the main card.)

So you can see ground vs upper output, shading and tuning side by side, per array. Name each array on the sites step — it defaults to your Solcast site name.

**Upgrading?** Drop-in. On reload, your existing `… Shading` entities keep their IDs but **move** onto each array's new device, and the PV Power / Tuned Tilt sensors appear alongside them. No config change or migration.

> Also in this beta line (**v1.10.0b1**): adaptive dampening now finds clear-sky periods from **measured irradiance** (clearness index `Kt = GHI / clear-sky GHI`, Open-Meteo, on by default) instead of the biased model cloud field — governed by the existing **Clearness index threshold** option, with a new `clear_sky_basis` attribute; the **PV Forecast Confidence** load-scheduling sensor (0–100, high/medium/low — a decision aid, never a forecast); **per-site shading dampening now actually engages** (the property forecast is split across same-orientation arrays by capacity share when no per-site forecast exists); and Open-Meteo irradiance is recorded as a true **half-hour mean**. Earlier (v1.9.x): config-wizard screenshots, the topology selector, and microinverter setups not needing a whole-system sensor.

</details>

Full history in the [CHANGELOG](CHANGELOG.md) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases).

---

## Prerequisites

### 1. Base integration

[BJReplay/ha-solcast-solar](https://github.com/BJReplay/ha-solcast-solar) must be installed and configured first. It's a hard dependency — Home Assistant won't set this up without it. You can only add this integration **once** (one property, one database).

### 2. Generation / export sensors

Point the integration at your inverter's sensors. Two kinds work:

- **Best — an energy counter** (`Wh`/`kWh`/`MWh`, e.g. your lifetime or daily generation total, and your grid-export total). The integration works out average power from how much the counter moved over each interval. Exact, and no helper needed.
- **Fallback — a rolling power helper** (`W`/`kW`). If you can't expose an energy counter, wrap your power sensor in a `mean_linear` statistics helper (below).

> ⚠️ **Don't use a raw instantaneous power sensor.** A single spot reading isn't the half-hour average and will skew the results. Use an energy counter, or the helper below.

You map these in the setup wizard (Step 1). Battery is optional; multi-site arrays are mapped in Step 6.

<details>
<summary>Rolling mean_linear power helper (only if you have no energy counter)</summary>

A continuous sliding-window sensor that never resets at the half-hour mark:

```yaml
sensor:
  - platform: statistics
    name: "PV Power 30min Rolling Mean"
    entity_id: sensor.YOUR_INVERTER_AC_POWER_SENSOR
    state_characteristic: mean_linear   # time-weighted mean (not plain "mean")
    max_age:
      minutes: 30
    sampling_size: 1800                  # raise it so samples aren't dropped
```

(Repeat for export and per-MPPT DC as needed.)
</details>

### 3. History storage

Powers dampening and tuning, and needs nothing — a built-in SQLite file (`config/solcast_solar_enhanced.db`) is created automatically. On by default.

### 4. Weather & irradiance (Open-Meteo — keyless, on by default)

Tuning and the standard dampening learn mainly from *clear-sky* periods, because cloudy ones say little about your panels. PV tilt tuning also needs solar **irradiance**, and without it tuning does not run. Both now come from [**Open-Meteo**](https://open-meteo.com/), which is **free and needs no API key** — it's enabled by default, so there's nothing to set up. It supplies the irradiance components (GHI/DNI/DHI) plus cloud cover and temperature.

> **OpenWeatherMap is now optional (legacy).** If you'd rather use OWM for cloud/temperature, enable it in setup **Step 3** and paste a free key — it then takes precedence for cloud/temperature, while irradiance still comes from Open-Meteo. A repair issue appears only if you disable Open-Meteo *and* don't configure OWM, leaving no weather source at all.

**Check it's working** after setup: the **Cloud Cover** sensor should show a real percentage and the repair issue (if any) should be gone. To make tuning useful on day one rather than waiting for fresh data, backfill irradiance onto your existing history with `tools/backfill_irradiance.py` (see [Standalone tools](#standalone-tools)).

---

## Installation

<p align="center">
  <a href="images/dashboard.png"><img width="700" alt="Solcast Solar Enhanced sensors in Home Assistant" src="images/dashboard.png"></a>
</p>

Set up the [Solcast PV Forecast](#1-base-integration) integration first: Home Assistant won't load this one without it.

### HACS or Marketplace (recommended)

Solcast Solar Enhanced is in the HACS default catalog, so there is no repository to add first. From Home Assistant 2026.11, HACS is built into Home Assistant as the **Marketplace**. It uses the same catalog, so use whichever your Home Assistant has.

**Home Assistant 2026.11 or later (Marketplace)**

1. Go to **Settings → Marketplace**. The first time you open it, read and accept its warning.
2. Search for **Solcast Solar Enhanced** and open it.
3. Select **Install**, check the version shown, then select **Install** again.
4. If **Settings → System → Repairs** asks for a restart, use it to restart Home Assistant.
5. Carry on at [Configuration](#configuration).

**Home Assistant 2026.10 or earlier (HACS)**

If you don't have HACS yet, [install it](https://hacs.xyz/docs/use/) first. The quickest way in is this button, which opens the integration's page in your own HACS. The first time you use one of these buttons, it asks for your Home Assistant URL.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=JimboHamez&repository=ha_solcast_solar_enhanced&category=integration)

Or find it yourself:

1. Open **HACS** from the Home Assistant sidebar.
2. Search for **Solcast Solar Enhanced** and open it.
3. Click **Download** (bottom right), then **Download** again to confirm.
4. Restart Home Assistant. A **Restart required** repair appears under **Settings**, and submitting it restarts for you.
5. Carry on at [Configuration](#configuration).

**Beta versions** are offered only if you ask for them. Go to **Settings → Devices & services → HACS** (or **Marketplace**) and open the **Solcast Solar Enhanced** device. Its **Pre-release** entity is disabled by default: enable it, then turn the switch on.

**Already installed from the custom repository?** You don't need to do anything. It is the same repository, so your install, settings, history and updates carry on. Upgrading Home Assistant to 2026.11 also carries it over to the Marketplace.

### Manual

Use HACS unless you have a reason not to: a manual install gets no update notifications.

1. Download the [latest release](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/latest) and copy its `custom_components/solcast_solar_enhanced` folder into your Home Assistant `config/custom_components/` directory. Create `custom_components` if it doesn't exist.
2. Restart Home Assistant.

Storage uses the Python standard library, so there's nothing to install. PV tuning uses **numpy**, which Home Assistant already ships (and which runs on a Raspberry Pi) — so a normal HA install needs nothing extra.

### Removing the integration

1. Go to **Settings → Devices & Services**, find **Solcast Solar Enhanced**, open the ⋮ menu on the entry and choose **Delete**. This removes the config entry along with every device and entity it created.
2. If you installed from the Marketplace, open **Settings → Marketplace → Solcast Solar Enhanced** → ⋮ → **Uninstall**. From HACS, open HACS → **Solcast Solar Enhanced** → ⋮ → **Remove**. For a manual install, delete `config/custom_components/solcast_solar_enhanced/`.
3. Restart Home Assistant.

Two things are deliberately left behind, because deleting them is not reversible:

- **The history database.** `config/solcast_solar_enhanced.db` (plus any `-wal`/`-shm` files beside it) holds every actual-vs-forecast record ever collected. Deleting the integration leaves it in place, so reinstalling picks up where you left off. Delete the file yourself if you want the history gone — from scratch, the dampening blend needs weeks of records before it carries real weight again.
- **Dampening factors already pushed to the base integration.** Removing this integration stops future pushes but does not undo the last one, so the Solcast PV Forecast integration keeps applying whatever factors it was last given. To clear them, call `solcast_solar.set_dampening` with 24 factors of `1.0` and no site: that both clears **granular dampening** (deleting `solcast-dampening.json`, where this integration's factors live) and resets the base's own hourly values. Clearing granular dampening in the Solcast PV Forecast options alone also works, but leaves those hourly values as they were. Leaving them in place is harmless but means your forecast stays shaded by the last measured curve.

---

## Configuration

Go to **Settings → Devices & Services → Add Integration → Solcast Solar Enhanced**.

The wizard has 5 steps (a 6th, **Per-site sensor mapping**, appears only when more than one Solcast site is detected).

### Step 1 — Site & System

> **Pre-filled for you on first setup.** If your Energy dashboard already lists your solar production and
> grid export, those counters are filled in here. A Fronius inverter's MPPT sensors are filled in too.
> Peak/off-peak or daily utility meters are traced back to the sensor they meter, or left blank if they
> can't be. Check each pre-filled field and change it if it's wrong. Reconfigure never pre-fills.

<p align="center">
  <a href="images/config-step1-site.png"><img width="420" alt="Step 1 — Site & System" src="images/config-step1-site.png"></a>
</p>

| Field | Description |
|---|---|
| Latitude / Longitude | Your site coordinates |
| System capacity (kW AC — inverter rating) | Your inverter's AC nameplate rating, **not** the panel DC total. Used only as the clipping ceiling: readings at or above `capacity × clipping threshold` are treated as inverter clipping and excluded from tuning and shading. Read from Solcast automatically when your sites report it; this field is the fallback |
| Panel tilt | 0° = flat, 90° = vertical |
| Panel azimuth | Solcast convention — 0° = North, **positive = West**, **negative = East**. E.g. +6 = 6° West of North |
| PV Generation sensor | Energy counter (recommended) or a rolling power helper |
| PV sensor type | `Auto-detect` (default), `Energy counter`, or `Averaged power` |
| PV Export sensor | Export energy counter (recommended) or a rolling helper |
| PV Export sensor type | As above, for export |
| MPPT 1/2 DC voltage + current | Optional — your inverter's per-string voltage/current sensors, for curtailment-detection capture. Leave MPPT 2 blank for single-tracker inverters. **Single-array systems only** — these fields are hidden for multi-array systems, which map per-array MPPT in Step 6 instead |
| Grid voltage sensor | Optional — the AC voltage your inverter measures at the grid connection. Each half-hour's maximum and median are recorded, so slots where high voltage made the inverter cut its output can later be told apart from shading. Recorded only for now |
| Inverter temperature sensor | Optional — recorded as each half-hour's maximum, to tell thermal derating apart from shading later. Recorded only for now |
| Grid power sensor | Optional — live power at your grid connection (W or kW, positive while importing, as the Energy dashboard uses it), updating at least once a minute. Each half-hour counts how often net power held steady while generation changed, which is how an export limit shows itself, whatever the limit is. Pre-filled from your Energy dashboard. Recorded only for now |
| Grid power sensor reports export as positive | Turn on if your grid power sensor reads positive while exporting. Off by default. Only the cut-step count uses the sign |
| Generation power sensor | Optional — your inverter's live output (W or kW), updating at least once a minute. Leave empty to use the MPPT sensors instead. Pre-filled from your Energy dashboard. Recorded only for now |
| Inverter limited status | Optional binary sensor that is **on** while the inverter holds its output down for any reason: an export limit, a network command or derating. Map your inverter's status onto it with a template (for a Sungrow string inverter, work state `0x8200` dispatch or `0x8100` derating). The share of each half-hour it was on is recorded. Recorded only for now |

### Step 2 — Storage

<p align="center">
  <a href="images/config-step2-storage.png"><img width="420" alt="Step 2 — Storage" src="images/config-step2-storage.png"></a>
</p>

| Field | Default | Description |
|---|---|---|
| Enable history storage | On | Toggle the built-in store on/off |
| Keep history for (days) | 0 | `0` keeps everything. A positive value prunes older rows daily to save space. Seasonal dampening works best with ≥ ~400 days |

The store lives at `config/solcast_solar_enhanced.db`. To browse it, point the [sqlite-web add-on](https://github.com/hassio-addons/addon-sqlite-web) at that path.

**Reading the store yourself.** Query the `slot_rows` view, not the tables under it. Since 1.15.0 the `slot_property` and `slot_site` tables keep every value as a scaled integer, and the view divides each one back to its normal unit. For example, a `dc_offmpp_min` of `1752` in `slot_site` is 17.52 minutes, and `slot_rows` returns it as `17.52`. `-1` means unknown in both. Each column's scale is in the [design document's column reference](DESIGN_DOCUMENT.md#column-reference). Until you run `compact_database`, an upgraded store also keeps the old `solcast_data` table, which is already in normal units.

### Step 3 — Weather & Irradiance

<p align="center">
  <a href="images/config-step3-weather.png"><img width="420" alt="Step 3 — Weather & Irradiance" src="images/config-step3-weather.png"></a>
</p>

Open-Meteo (keyless) is on by default and powers tuning & dampening (see [§4 above](#4-weather--irradiance-open-meteo--keyless-on-by-default)). OpenWeatherMap is an optional legacy alternative for cloud/temperature.

| Field | Default | Description |
|---|---|---|
| Enable Open-Meteo | **On** | Keyless irradiance (GHI/DNI/DHI) + cloud/temperature |
| Enable OWM | **Off** | Optional legacy cloud/temperature source; needs a key |
| OWM API key | — | Free key from openweathermap.org (only if OWM enabled) |

If you enable OWM, the key is tested against the API before the step is accepted — a rejected key, an unreachable service or a blank key each fail here with a message rather than being stored and failing quietly on every later fetch. Note that a newly created OpenWeatherMap key can take a couple of hours to activate, so a brand-new key may legitimately be rejected at first.

### Step 4 — Battery Storage

<p align="center">
  <a href="images/config-step4-battery.png"><img width="420" alt="Step 4 — Battery Storage" src="images/config-step4-battery.png"></a>
</p>

Optional. Leave it all blank if you have no battery. Battery charging is currently only stored and shown on the **Battery Charge 30min Average** sensor. It does not affect tuning or dampening, and is kept for the planned load-window entities and battery-full curtailment ([issue #85](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/85)).

| Field | Description |
|---|---|
| Battery charging power sensor | Average battery power over the last 30 minutes, ideally a `mean_linear` statistics helper. Positive while charging, negative while discharging. W or kW, converted automatically. Only power sensors are listed |
| Sensor reports charging as negative | Tick if your battery sensors use the opposite sign. Applies to the averaged and net sensors |
| Use a raw battery sensor as a fallback | Read one of the sensors below when the averaged sensor is not set or reads zero |
| Raw sensor type | **Net power**: one signed power sensor. **Charge-only**: a sensor that is never negative |
| Net battery power sensor | Signed battery power, W or kW. Discharging is ignored |
| Battery charge-only sensor | Charging power (W/kW) or a cumulative charge energy counter (Wh/kWh), read like the PV inputs |

Upgrading from 1.14 or earlier: the averaged sensor used to be on Step 1. It has moved here and keeps its value, so there is nothing to re-enter.

### Step 5 — PV Tuning & Dampening

<p align="center">
  <a href="images/config-step5-tuning.png"><img width="420" alt="Step 5 — PV Tuning & Dampening" src="images/config-step5-tuning.png"></a>
</p>

| Field | Default | Description |
|---|---|---|
| Auto PV tuning | On | Run tilt optimisation daily (azimuth is held at your configured value) |
| Auto dampening | On | Recalculate and push dampening every 6 hours. This takes over Solcast PV Forecast's dampening: see [granular dampening](#about-the-base-integrations-granular-dampening-setting) |
| Warn when tuning disagrees with Solcast orientation | On | Raise a repair issue when the tuned tilt differs from the Solcast tilt by more than 15°. Advisory only: dampening is applied either way. See [the example](#get-told-when-the-tuned-orientation-disagrees-with-solcast) for when it can fire |
| Sun-position dampening (sharp horizon, beta) | Off | Build each half-hour's factor from records taken with the sun in nearly the same place, in all weather. For an array behind a sharp obstruction such as a building or tree line. Leave off for an unshaded or softly shaded array, where it is slightly worse than the standard estimator |
| Cloud threshold % | 20 | OWM-cloud clear-sky gate: records below this count as clear-sky (used only when Open-Meteo is off) |
| Max cloud % to include | 60 | Dampening ignores records above this (used only when Open-Meteo is off) |
| Clearness index threshold | 0.75 | Clear-sky gate when Open-Meteo is on (the default): a half-hour counts as clear when `Kt = GHI ÷ clear-sky GHI` is at or above this. More reliable than total cloud %, which over-rejects clear slots with harmless high/mid cloud |
| Clipping threshold | 0.95 | Fraction of capacity at which clipping is assumed |
| Grid export limit (kW) | 0 | Tuning excludes records capped at this limit, and dampening scores them neutral rather than as shading; 0 = disabled. A limit above 0 in the base integration is read automatically and takes precedence; the base's default of 0 counts as not set, so the value here applies. Detection uses the **peak** export within each half hour, not its average, so a slot that was capped for only part of the interval is still recognised — this needs your export sensor to be kept in the recorder (it is, unless you have excluded it) |

### Step 6 — Per-site sensor mapping (multi-site only)

<a href="images/config-step6-sites.png"><img align="right" width="340" alt="Step 6 — Per-site sensor mapping" src="images/config-step6-sites.png"></a>

Shown when more than one Solcast site is detected. Sites are auto-discovered from the base integration (orientation and capacity come from Solcast). For each site you map its generation sensor, and optionally its per-string DC sensors.

This page appears only for multi-array systems — a single-array system relies on the system-wide sensors from Step 1 and never sees it. It opens by asking **how your arrays are measured**, then shows only the fields that topology needs:

- **Each array has its own generation sensor** (microinverters, e.g. Enphase, or one inverter per array): map each array's own AC/generation sensor; there's no DC field. Each array's field starts **empty** — the same sensor on two arrays would record the whole property's output on each, so that is flagged with an error rather than accepted.
- **One shared inverter, split by DC** (a single multi-string inverter, e.g. Fronius, Sigenergy): put the *same* whole-system AC sensor on every array and give each its **DC/MPPT sensor(s)**, so the shared AC is split between arrays by DC share. Here the AC field *is* pre-filled with Step 1's system-wide PV Generation sensor, since every row carries that same entity. The DC field takes **more than one entity per array** — if an array is wired across several MPPTs (say 4 MPPTs grouped into 2 Solcast sites), select all of that array's trackers and they are summed before the share is taken. Only the ratio is used, so this is exact rather than an approximation. Leaving an array with no DC sensor, or using different AC sensors, is flagged with an error rather than silently dropped.
- **One combined meter, no per-array data** (e.g. a **Tesla Powerwall 3**, or any single revenue meter): choose this when one sensor reports the whole system and no per-string DC is exposed. Nothing is mapped, the step needs no other input, and the property is tracked as one system. This is not a limitation of the integration but of the measurement: per-array output cannot be recovered from a single summed reading, and splitting it by forecast share would only re-label the property-wide figure. You still get full adaptive dampening — the curve is **per half hour**, so an east array dominating the morning and a west one dominating the afternoon are captured naturally; what you don't get are the per-array sensors and per-array tuning.
- The per-site **MPPT voltage/current** fields are the per-array home for MPPT trackers (diagnostics). For multi-array systems they live *here only* — Step 1 hides its MPPT fields. If you're upgrading from an older version that had MPPT entities on Step 1, they're suggested on the first two arrays here for you to confirm (and cleared from Step 1 on save).

See [Multi-site](#multi-site) for how shared inverters are split between arrays.

> **Heads up:** the base integration's own **automatic dampening** must be **disabled** (Solcast PV Forecast → Configure). While it's on, the base rejects manual dampening, so this integration can't apply its factors. It detects this, skips the push and raises a repair issue: see [Solcast PV Forecast's own automatic dampening](#solcast-pv-forecasts-own-automatic-dampening).

---

<br clear="all">

## How it works

- **PV tuning** runs daily: it searches for the panel tilt that best explains your clear-sky generation, holding azimuth at your configured value, and reports it on the **Tuned Panel Tilt** sensor. How many records it needs:
  - **10 to run.** A run needs at least 10 usable clear-sky half hours that carry Open-Meteo irradiance and are not clipped or export-capped. It uses the most recent 2,000.
  - **No fixed number to report a tilt.** A tilt is shown only when the fit actually pins it down. That depends on how tight the fit is, not on how many records there are, so Tuned Tilt can read *unknown* for weeks or months on a real roof (see [Known limitations](#known-limitations)). The attributes always show the tilt the fit produced and why it was withheld.
  - **50 for the orientation warning.** The repair issue for a tuned tilt that disagrees with Solcast needs at least 50 records in the run, as well as a tilt that was pinned down.

  Clear-sky half-hours are selected by a measured **clearness index** (`Kt = GHI ÷ clear-sky GHI`) when Open-Meteo is on — avoiding total cloud %'s habit of rejecting genuinely clear slots that had harmless high/mid cloud (in cloudy winters that gate can reject *every* clear record, starving the optimiser). Backfilling irradiance with [`tools/backfill_irradiance.py`](#backfill-irradiance) lets existing history count straight away.
- **Adaptive dampening** compares your actual output to the forecast across a seasonal day-of-year window (28 days back, 14 forward), weighting each record by how clear the sky was and how close the sun was to the same position. It starts at a neutral no-op and ramps toward the measured correction as data builds, then pushes 48 half-hourly factors to Solcast via `set_dampening`, one set per Solcast site. The base integration's own dampening factors are never read into this — the correction is learned purely from your history.
- **Curtailment** — when your inverter is export-limited, that capped output is detected and handled so it doesn't look like shading: tuning excludes it, and dampening limits the forecast to what could have been exported, so a capped half hour counts as neutral rather than as shading.

Full detail — the confidence model, the weighting maths, convergence timelines by climate, and design decisions — lives in the [design document](DESIGN_DOCUMENT.md).

### About the base integration's "granular dampening" setting

The Solcast PV Forecast integration has a **granular dampening** option (its `site_damp` setting). It decides which set of factors the base applies: with it **off** the base uses its own traditional 24 hourly values from its options; with it **on** the base uses a per-site `solcast-dampening.json` file. This integration always pushes **per-site** factors — one set per configured array, or, without arrays configured, the property-wide curve sent to each of your Solcast sites — and the base turns granular dampening **on automatically** whenever it receives one. Consequences worth knowing:

- **You don't need to tick the box, and un-ticking it won't stick.** Clearing it makes the base delete the granular file and fall back to its traditional hourly values — which this integration doesn't maintain, since a push there would delete the per-site file. Your dampening therefore reverts to whatever those values are (see the next-to-last point below), until the next 6-hourly push turns granular back on. If you genuinely want dampening off, disable it here rather than fighting the checkbox.
- **A stale `all` entry overrides everything — this integration now warns you.** If that file contains an `all` key, the base uses it and ignores every per-site entry. This integration only writes per-site keys so it can't create one, but a manual `set_dampening` call with 48 factors and no `site` will — the base assigns those to `all` automatically. Symptom without the warning: per-site factors look correct in the file but have no effect. You'll now get a repair notification instead.
- **Every site in the file must use the same number of factors.** The base discards the whole file otherwise, leaving *every* site undampened. This integration pushes 48 (half-hourly), but if a site it doesn't manage holds 24 — a hand-written entry, say — it pushes 24 to match. If the other sites already disagree among themselves, adding ours can't help, so it skips the push and raises a repair notification.
- **The base's hourly values are left as they are.** This integration writes them only when it finds no Solcast site to push to. Otherwise it never changes them, so hourly dampening you set by hand is kept. While granular dampening is on the base ignores those values, so hand-set ones stop applying. They apply again if you turn **Auto dampening** off here and clear granular dampening in Solcast PV Forecast. A single-site install upgraded from 1.12 or earlier may still hold that release's last hourly curve. To clear it, see [Removing the integration](#removing-the-integration). 1.13.0 to 1.14.0b1 reset those values to `1.0` on the first cycle. That reset could not tell its own curve from one you set by hand, so it was removed.
- **Sites you haven't configured here get no dampening at all.** Once granular is on, a Solcast site absent from that file receives a flat `1.0` — it does *not* inherit the base's traditional hourly values. So if you add a third array in Solcast, configure it here too, or it'll silently run undampened.

Turning the base's own **automatic dampening** on is a separate matter, covered next.

### Solcast PV Forecast's own automatic dampening

Solcast PV Forecast has a dampening model of its own, its **automatic dampening** option. The two don't run together. While it's on, Solcast PV Forecast refuses dampening from any other integration, so the factors this integration measures from your own history never reach your forecast.

When this integration finds it on, it skips its push and raises a **repair issue** that says so, instead of failing quietly. Pick one:

- **To use this integration's dampening,** turn automatic dampening off in Solcast PV Forecast's options. That empties its dampening table, so this integration sends its factors at its next half-hourly update rather than waiting for the six-hourly run, and the repair issue clears.
- **To keep Solcast PV Forecast's,** turn **Auto dampening** off in this integration's [Step 5](#step-5--pv-tuning--dampening). The repair issue clears, and history, tuning and the sensors carry on as before.

Which Solcast PV Forecast versions this integration is checked against is listed under [Compatibility](#compatibility).

### Multi-site

When the base integration has more than one rooftop array, each is stored, tuned and dampened separately (keyed by its Solcast `resource_id`) alongside the property-wide aggregate. Single-site behaviour is unchanged.

The per-site step asks which of these three topologies you have, then shows only the matching fields:

- **Dedicated AC per array (simplest).** If every array is independently metered — microinverters (e.g. Enphase) or one string inverter per array — map each site's own AC/generation sensor. There's no DC field in this mode; each site reports its own AC directly, no apportionment needed.
- **Shared inverter AC.** If several arrays share one AC sensor (a single multi-string inverter, e.g. Fronius), put that same AC sensor on every array and give each its per-string DC sensor; the integration splits the measured AC between them by each array's share of the DC reading (`ac × dcᵢ / Σ dc`), so each array can still be tuned individually. Every array in this mode needs a DC sensor and they must share one AC sensor — otherwise the wizard shows an error rather than silently dropping an array.
- **One combined meter, no per-array data.** If a single sensor reports the whole system and nothing per array is exposed (a Tesla Powerwall 3, say), nothing is mapped and the property is tracked as one system. There are no per-array sensors or per-array tuning, because per-array output can't be recovered from one summed reading.

---

## Sensors

| Sensor | Unit | Description |
|---|---|---|
| Forecast Now | kW | Current 30-min PV forecast (from base integration) |
| Forecast Today | kWh | Total forecast for today (from base integration) |
| Tuned Panel Tilt | ° | Optimised tilt from PV tuning (carries `n_records`, `mae_kw`, `capacity_scale`, `azimuth_tuned: false`, and a `per_site` attribute in multi-site mode). **Reads *unknown* when the fit cannot determine a tilt** — see `tilt_unidentifiable_reason`, `fit_rel_error` and `unidentified_tilt` in the attributes |
| Tuned Panel Azimuth | ° | Your configured azimuth — **not tuned** (azimuth is non-identifiable from this data). Reported for reference only |
| Tuning RMSE | kW | Goodness of fit for the tuned tilt |
| Tuning Export Limited Excluded | — | Records dropped from the last tuning run by the export-limit filter |
| Database Records | — | Total records in the store |
| MPPT DC Voltage (max) | V | Diagnostic — highest captured string voltage this cycle (per-tracker detail in attributes). Unavailable until per-string DC sensors are configured |
| Dampening Hours with DB Data | — | How many of the 48 half-hour slots have factors backed by stored history (per-hour `hour_NN_factor`, `hour_NN_alpha`, `hour_NN_quality_records` and similar, plus `estimator` and `orientation_diverged`, in attributes). The name predates half-hourly factors |
| Current Hour Dampening | — | *Diagnostic, disabled by default.* The dampening factor in effect right now (1.0 = none) — for the current half hour, or the current hour if the base was given hourly factors (`period_start` / `period_minutes` say which) — with `raw_factor`, `alpha`, `source`, `orientation_diverged` and `pushed` in attributes. A sensor state rather than an attribute, so it graphs over the day |
| Weather Temperature | °C | Current temperature (Open-Meteo, or OWM if configured) |
| Cloud Cover | % | Cloud cover (Open-Meteo, or OWM if configured) |
| Battery Charge 30min Average | kW | From the configured battery sensor (restored across restarts) |
| PV Power 30min Average | kW | Average generation for the period (restored across restarts) |
| PV Export 30min Average | kW | Average export for the period (restored across restarts) |
| PV Forecast Confidence | 0–100 | Short-horizon load-scheduling decision aid — how well recent output is tracking the forecast (`rating` high/medium/low + `recent_bias` in attributes). A decision aid, not a forecast; never pushed to the base |
| Shading Loss (Measured) | % | *Diagnostic.* Share of output lost to a blocked **sun**, from a fitted sky map of your roof — with the worst compass bearing and elevation, and whether the shadow is even across the panels or hitting bypass diodes. **Advisory only: never pushed to Solcast** |
| Base Integration Status | — | `connected` or `not_detected` |

All sensor names above are **translated into your Home Assistant language** (11 locales ship with the integration); the English names are shown here. Existing entities keep the entity IDs they were registered with, so nothing breaks on upgrade — but note that on a *fresh* install in a non-English language, Home Assistant builds each entity ID from the translated name, so the IDs will not be the English ones listed here. Check the entity IDs in Home Assistant before writing automations against them.

**About Shading Loss (Measured).** It answers a different question from the dampening factors. Dampening asks "how much less than forecast does this hour usually produce?"; this asks **"where in the sky is something in the way?"** — building a map of your roof's horizon from the irradiance and output already in the database, and reporting the direction and sun height where the loss bites. It also says *what kind* of shadow it is: one lying evenly across the panels loses power in proportion to the area covered, while one triggering the bypass diodes does not, and only the first kind can be modelled by a simple factor at all. It is **read-only** — nothing here is sent to Solcast and your dampening is unchanged. Below about 15° of sun elevation the method cannot cleanly separate a blocked sun from a blocked sky, so it flags rather than hides that; and shading that dims *every* array on the property equally is invisible to it.

### Per-site sensors (multi-site only)

When you configure more than one array, each array gets **its own HA device** (grouped on its own card, nested under the main integration device), carrying these entities:

| Sensor | Unit | Description |
|---|---|---|
| `<array>` PV Power 30min Average | kW | That array's measured generation for the period (DC-share apportioned for shared-inverter setups; `pv_estimate` + `capacity_kw` in attributes) |
| `<array>` Shading | — | Average daytime dampening factor (1.0 = no shading, < 1 = measured structural shading), with orientation, `shading_pct`, confidence and clear-sky basis in attributes |
| `<array>` Tuned Tilt | ° | Optimised tilt from that array's last PV tuning run (fit RMSE, `tuning_records` and configured tilt/orientation in attributes). Reads *unknown* when the fit cannot determine a tilt |
| `<array>` Azimuth | ° | That array's orientation as configured in Solcast — held fixed, never tuned |
| `<array>` Tuning RMSE | kW | *Diagnostic.* That array's tuning fit error; the trust signal for its tuned tilt (lower = tighter fit) |
| `<array>` Current Hour Dampening | — | *Diagnostic, disabled by default.* The dampening factor in effect for that array right now (current half hour) — the per-array counterpart to the property-wide sensor above, so differently-shaded arrays can be watched apart |
| `<array>` Shading Loss (Measured) | % | *Diagnostic.* That array's own shading sky map — which direction and how low the sun has to be before something blocks it. Advisory only |

Each array's display name comes from the **sites** config step (defaults to its Solcast site name).

---

## Services

| Service | Description |
|---|---|
| `solcast_solar_enhanced.run_pv_tuning` | Force immediate PV tuning |
| `solcast_solar_enhanced.run_dampening_update` | Force immediate dampening recalculation and push |
| `solcast_solar_enhanced.fetch_weather` | Force an immediate refresh of every enabled weather/irradiance source (Open-Meteo, OWM) |
| `solcast_solar_enhanced.compact_database` | Drop the old-format history table and reclaim its space, about three quarters of the file. Refuses until the last seven days agree in both formats |

All four take no parameters and act on the configured entry. They stay registered even while the integration is unloaded, so automations that reference them keep validating; calling one in that state raises an error telling you the integration isn't loaded, rather than doing nothing.

They also raise when the work itself fails, rather than logging quietly and reporting success — so an automation step built on one will stop instead of carrying on as though it had run. `fetch_weather` additionally refuses when no weather source is enabled at all, since there would be nothing to fetch.

---

## Examples

> The entity IDs below are the **English** defaults. On a non-English install Home Assistant builds them from the translated names, so check yours under **Developer tools → States** before copying anything.

### Run a heavy load when the forecast is being trusted

*PV Forecast Confidence* scores how well the last few hours of real output tracked the forecast. It is a scheduling aid, not a forecast — high confidence means "today's forecast is behaving", which is when it is safe to commit a dishwasher or a car charge to it.

```yaml
automation:
  - alias: Charge the car on a forecast we can trust
    triggers:
      - trigger: numeric_state
        entity_id: sensor.solcast_solar_enhanced_pv_forecast_confidence
        above: 75
    conditions:
      - condition: numeric_state
        entity_id: sensor.solcast_solar_enhanced_forecast_now
        above: 3.0
    actions:
      - action: switch.turn_on
        target:
          entity_id: switch.ev_charger
```

### Re-tune after you change something physical

Tuning runs itself every 24 h, so this is for when you have just cleaned the panels, cut back a tree, or corrected the tilt in Solcast and do not want to wait a day to see the effect.

```yaml
automation:
  - alias: Re-tune after panel maintenance
    triggers:
      - trigger: state
        entity_id: input_boolean.panels_cleaned
        to: "on"
    actions:
      - action: solcast_solar_enhanced.run_pv_tuning
      - delay: "00:01:00"
      - action: solcast_solar_enhanced.run_dampening_update
```

### See what dampening is actually being applied right now

*Current Hour Dampening* is disabled by default (it is diagnostic) — enable it under the device page first. It reports the factor for the current half hour, which is what the base integration is applying to that half hour's forecast. (The name dates from when factors were pushed hourly; if the base was given hourly factors — no Solcast site discovered, or another site in its file holds 24 — it reports the hour instead, and `period_minutes` reads 60.)

```yaml
template:
  - sensor:
      - name: Shading loss right now
        unit_of_measurement: "%"
        state: >
          {% set f = states('sensor.solcast_solar_enhanced_current_hour_dampening') | float(1) %}
          {{ ((1 - f) * 100) | round(1) }}
```

### Get told when the tuned orientation disagrees with Solcast

This also raises a repair issue, so the automation is only worth adding if you want it pushed to your phone. It is **advisory** — dampening is still applied either way. It can only fire once a tuning run used at least 50 records *and* pinned the tilt down, and then only when that tilt is more than 15° from Solcast's. While Tuned Tilt reads *unknown*, it stays silent.

```yaml
automation:
  - alias: Notify on orientation divergence
    triggers:
      - trigger: state
        entity_id: sensor.solcast_solar_enhanced_dampening_hours_with_db_data
        attribute: orientation_diverged
        to: true
    actions:
      - action: notify.mobile_app
        data:
          message: >
            Tuned orientation no longer matches the Solcast site configuration.
```

### Turn on debug logging

```yaml
logger:
  default: warning
  logs:
    custom_components.solcast_solar_enhanced: debug
```

---

## Troubleshooting

**Start with a diagnostics download.** On the integration page choose **⋮ → Download diagnostics**. It contains the effective configuration, the last collector readings, the full half-hour dampening curve, the tuning fit and the store's coverage — enough to answer most "why is it doing that?" questions without any screenshots. Your OpenWeatherMap key and your site coordinates are redacted; everything else is measurement data, so it is safe to attach to an issue.

**Sharing your database.** If you're asked for the history file, `config/solcast_solar_enhanced.db`, **disable the integration before you copy it**: **⋮ → Disable**, copy the file, then **Enable** again straight away. The database runs in WAL mode, so recent writes sit in a side-file, `solcast_solar_enhanced.db-wal`, until SQLite merges them in. A copy of the `.db` alone taken while the integration is running can be missing days of recent data. Disabling closes the database, which merges the side-file in and removes it, so the `.db` is then complete on its own. Your settings and history are kept. **Timing:** do it just after :00 or :30, when the integration has just written its row, and have it enabled again before :15 or :45. Re-enabling runs an update straight away, and one made in the first quarter-hour just repeats the row already written. Later than that, it writes the next half-hour's row early from partial data. If you'd rather not disable it, zip `solcast_solar_enhanced.db`, `-wal` and `-shm` together instead. Close the SQLite Web add-on first if you have it, because an open viewer stops the merge. GitHub won't accept a bare `.db` as an attachment, so zip it either way. The file holds your production history and, through its sun-position columns, your approximate location; say so in the issue if you'd rather send it privately.

| Symptom | Likely cause | What to do |
|---|---|---|
| **Dampening seems to have no effect** | The base integration's *automatic dampening* is on — it rejects manual `set_dampening`, so we skip the push entirely | Turn automatic dampening off in the base integration's options. A repair issue says when this is the cause; see [Solcast PV Forecast's own automatic dampening](#solcast-pv-forecasts-own-automatic-dampening) |
| **…still no effect** | A pre-existing `all` key in the base's granular dampening file shadows every per-site key | Check the repair issues — we detect this and raise one. Clear the `all` entry (a global `set_dampening` call, or the base's own UI) and our next push will land |
| **Dampening factors are all 1.0** | Not enough history yet. The blend ramps from a neutral 1.0 toward the measured ratio as quality-weighted records accumulate | Check `hour_NN_alpha` and `hour_NN_quality_records` in the *Dampening Hours with DB Data* attributes, or `alpha` on *Current Hour Dampening*. In winter, or after a database reset, this legitimately takes weeks |
| **Shading sensor shows a real loss but the pushed factors stay near 1.0** | Before 1.10.3, two defects held the confidence weight `alpha` low: the average-quality term fell as history grew, and the seasonal window was permanently half-empty on a first-year install | Update to 1.10.3. `alpha` should rise substantially and the curve should deepen — the *measured* ratio was always right, only the amount applied was wrong. Compare `hour_NN_alpha` in the *Dampening Hours with DB Data* attributes before and after |
| **Tuned Tilt reads *unknown*** | By design — the fit could not actually determine a tilt, and reporting one you might apply to Solcast would make your forecast worse | Read `tilt_unidentifiable_reason`, `fit_rel_error` and `unidentified_tilt` in the attributes. `railed` means the best fit sat on a search bound; `fit_too_loose` means the residual was too large relative to output |
| **Two arrays, but the wizard never shows the sites step** | Before 1.11.1, site discovery only recognised rooftop sensors whose entity id contained `solcast`. Rooftops created on a Home Assistant core before 2026.4 are named `sensor.<site>` and keep that id forever, so every one was dropped and the property was treated as a single array ([discussion #65](https://github.com/JimboHamez/ha_solcast_solar_enhanced/discussions/65)) | Update — rooftops are now recognised by their integration, not their name. On an older version, renaming each rooftop's entity id to `sensor.solcast_pv_forecast_<site>` in **Settings → Devices & services → Entities** is a workaround |
| **Per-site sensors read 0 or *unknown*** | The base integration is not exposing per-site forecast detail, and the arrays' azimuths differ by more than 10°, so we will not invent a capacity split | Confirm the base's `detailedForecast-<resource_id>` attribute exists. With divergent orientations, per-site dampening needs real per-site detail |
| **Midday shading looks diluted on a clipping inverter** | The clipping filter is not firing, so saturated midday records stay in the dataset and pull the ratio toward 1.0 in the highest-value hours | Check *System capacity* is your inverter's **AC** rating, not the panel DC total. Before 1.10.1 the field was mislabelled "kW DC"; entering the DC figure on a DC-oversized array puts the ceiling out of reach ([#59](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/59)). It is now read from Solcast automatically where available, and a repair issue is raised if your stored value still looks like a DC figure |
| **Database Records is not growing** | Storage disabled, or the base integration is not loaded | Check *Base Integration Status* reads `connected`, and that Storage is enabled in the options |
| **Base Integration Status reads `not_detected` although the base works** | Before 1.10.2 we looked for the base in a place Solcast PV Forecast 4.6.0 stopped using | Update to 1.10.2 ([#64](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/64)). The sensor was cosmetic — collection, tuning and dampening were unaffected. If it still reads `not_detected` on 1.10.2+, the base's own config entry really has failed to load; check its status in **Settings → Devices & services** |
| **Weather Temperature / Cloud Cover unavailable** | No weather source is enabled, or the last fetch came back empty | Enable Open-Meteo (keyless) in the Weather step. *Unavailable* here means "no source", not "zero" |
| **MPPT DC Voltage unavailable** | No per-string DC sensors are configured | Optional feature — map them in the sites step if your inverter exposes per-tracker voltage and current |
| **Entity IDs don't match the docs** | On a fresh non-English install, Home Assistant derives entity IDs from the *translated* names | Look the real IDs up in **Developer tools → States** |

---

## Known limitations

Stated plainly, because most of these are consequences of what the data can and cannot support rather than bugs waiting to be fixed:

- **Tilt is frequently not identifiable, and azimuth never is.** Rescaling plane-of-array irradiance from one tilt to another leaves only ~1–2% shape residual across the plausible range, and the least-squares capacity scale absorbs almost all of it — so the best-fit tilt is often set by noise. We detect the two clear failure cases and report *unknown*. What this does **not** catch is a fit that is confidently wrong: a moderate low-sun deficit can bias the tilt down while the fit stays tight. Treat a reported tilt as a hint, not an instruction. Azimuth is not tuned at all — it is degenerate with the irradiance-to-power time offset — so *Tuned Panel Azimuth* only echoes what you configured.
- **Dampening needs clear-sky history, and winter is slow.** The confidence blend `α` is a function of quality-weighted record count, so real, strong morning shading can sit largely suppressed for weeks after a fresh install or a database reset — not because the shading was not measured, but because too few clear records have accumulated to trust it yet.
- **The clear-sky gate is GHI-based.** The clearness index `Kt` uses global horizontal irradiance, which admits beam-poor days — thin high cloud or haze that leaves GHI looking healthy while direct beam is gone. A beam-fraction test is the known fix and is not implemented yet.
- **The shading ratio's clean denominator cannot be backfilled.** The ratio divides by the base's forecast *before* our dampening was applied, which the base only retains for about 28 days. Rows written before that window fall back to the dampened figure, whose ratio is biased toward 1.0. `undampened_records` in the *Dampening Hours with DB Data* attributes tells you how many records have the clean denominator; it only climbs as new data arrives.
- **Per-site forecasts are sometimes apportioned, not measured.** Many base installs don't populate the per-site `detailedForecast` attribute. We fall back to splitting the property-wide forecast by capacity share, but only when the arrays' azimuths agree within 10° — a per-slot capacity split across divergent orientations would invent timing that isn't there. Arrays that fail that test get no per-site forecast, and so no per-site dampening.
- **Our push and the base's granular dampening are coupled.** Pushing per-site factors switches the base's `site_damp` option on automatically, and un-ticking it is undone by our next 6-hourly push. A global push and a per-site push are mutually destructive, so every push names a site — single-site installs included. The one exception is the fallback when no Solcast site can be discovered, which pushes the base's global hourly values instead.
- **Curtailment is only detected where an export limit can see it.** A capped interval is recognised from export sitting at the limit, so nothing is detected when no export limit is configured, when no export sensor is mapped, or when the real constraint is something below the configured figure — the inverter's own AC rating, or a dynamic DNSP limit. A zero-export install whose battery fills mid-afternoon is the clearest gap: the output is genuinely capped, and it currently reads as shading ([issue #85](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/85)).
- **Off-MPP minutes count dawn and dusk.** Before the inverter starts tracking and after it stops, every string sits near open circuit with almost no current. That is exactly what `dc_offmpp_min` looks for, so the first and last lit half-hours often show some minutes at very low output. This is left in on purpose: a power or irradiance floor would also hide a real hold at low output. Whatever uses the column later has to require real output in the same slot. Nothing reads it yet.
- **Battery support is not exercised on live hardware.** The battery read paths are covered by the test suite, but the author's system has no home battery, so they have never run against a real one. Treat battery features as the least-proven part of the integration.
- **Seasonal queries do a full table scan.** The day-of-year window is a computed expression with no index behind it. Harmless at the sizes a single property produces; noted in the [design document](DESIGN_DOCUMENT.md#roadmap) alongside the retention plan.
- **One property per Home Assistant instance.** `single_config_entry` is set: there is one base integration, one property and one shared database.

---

## Standalone tools

`tools/standalone_tuning.py` runs the same tilt optimisation outside Home Assistant, against the SQLite store or a CSV export — handy for experimenting without waiting for the daily run.

```bash
# Whole-property tuning from the built-in store
python tools/standalone_tuning.py --sqlite config/solcast_solar_enhanced.db --capacity 6.6

# One site, seeded with that array's orientation
python tools/standalone_tuning.py --sqlite config/solcast_solar_enhanced.db \
    --site b68d-c05a --capacity 5 --tilt 30 --azimuth 67.5

# Every site in the table
python tools/standalone_tuning.py --sqlite config/solcast_solar_enhanced.db --all-sites
```

Requires `numpy`. Run `--help` for all options.

### Going back to an older version

Up to 1.14.0 (and the 1.15.0b1 and b2 betas), the history lived in one table. From 1.15.0 it lives in a smaller format, and until you run `compact_database` the old table is written too. So:

- **Before compacting**, reinstalling 1.14.0 or 1.15.0b2 just works, with all your history. Anything it records meanwhile is carried over when you upgrade again.
- **After compacting**, rebuild the old table first, with the integration disabled, from a checkout of this repository:

  ```bash
  python tools/downgrade_v2.py --sqlite config/solcast_solar_enhanced.db
  ```

  Or restore `solcast_solar_enhanced.db.pre-v2.bak`, which is kept for 30 days after compaction (anything recorded since the upgrade is then lost).
- **From 1.16.0 back to 1.15.0** just works. The columns 1.16.0 added stay in the file, unread, and are used again when you upgrade.
- **A new install** starts in the compact format, so the same applies: run `tools/downgrade_v2.py` first if you want 1.14.0 or 1.15.0b2 to see its history.
- **Installing an older version over a database a newer one wrote** leaves the database untouched: it is opened read-only, nothing is recorded and no dampening is sent, and a repair issue says so. Reinstall the newer version to carry on.

### Backfill irradiance

`tools/backfill_irradiance.py` fills the `ghi`/`dni`/`dhi` columns on existing rows from Open-Meteo's free history, so transposition-based tilt tuning is useful immediately instead of waiting months for fresh data to accumulate. Safe to re-run (fills only rows still missing irradiance). Needs only plain Python 3, but run it from a checkout of this repository: it reads the store through the integration's own storage module.

```bash
python tools/backfill_irradiance.py --sqlite config/solcast_solar_enhanced.db \
    --lat -37.9046 --lon 145.0362 --weather
```

- **`--source forecast`** (the default) reads the same 15-minute data the integration collects live, averaged the same way. **`--source archive`** reads ERA5 hourly reanalysis instead: it reaches further back but matched live values less closely (GHI error 87 W/m² against 54).
- **`--weather`** also replaces cloud cover and temperature on the rows it fills. Use it only when Open-Meteo is your weather source. With an OpenWeatherMap key configured, leave it off: those values came from OpenWeatherMap.

The integration also fills gaps itself. If an Open-Meteo request fails, the next successful one fills every daylight half-hour it missed in the last 48 hours. The tool is for anything older, or for an install that ran without Open-Meteo.

---

## Roadmap

- **Curtailment detector (DC-telemetry).** Tells real curtailment apart from shading on the DC side. Phase 1 (dampening clip-forecast) and Phase 2 (per-string DC capture + diagnostic sensor) are done; a self-calibrating per-string voltage model is next as telemetry accumulates.
- **Emergency-backstop and variable export limits** — recognising market-operator and dynamic DNSP curtailment so those intervals aren't mistaken for shading.

See the [design document](DESIGN_DOCUMENT.md#roadmap) for the full plan and the database schema.

---

## Compatibility

| Component | Version |
|---|---|
| Home Assistant | 2026.8.0+ |
| Python | 3.14.2+ (what Home Assistant 2026.8 requires) |
| Storage | stdlib `sqlite3` — no install |
| numpy | PV tuning — 1.21.0+ (ships with Home Assistant) |
| Solcast PV Forecast (base integration) | 4.5.2 to 4.7.0 checked |

**Solcast PV Forecast versions.** This integration relies on four parts of Solcast PV Forecast: its rooftop sensors, to find your sites; the detailed forecast on its forecast sensor; the undampened forecast from its `query_forecast_data` action; and its `set_dampening` action, with the per-site dampening file behind it. Each release from 4.5.2 to 4.7.0 has been checked against those four, and the maintainer's own system runs 4.5.2. A later release will usually work too, but it hasn't been checked until it's listed here. A daily check runs against the newest Solcast PV Forecast release and flags any change to those four parts. If dampening stops landing after you update Solcast PV Forecast, see [Troubleshooting](#troubleshooting) and open an issue.

Features Solcast PV Forecast adds that overlap this integration aren't supported alongside it. Its automatic dampening is one: see [Solcast PV Forecast's own automatic dampening](#solcast-pv-forecasts-own-automatic-dampening).

---

## Home Assistant quality scale

This integration is measured against Home Assistant's [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/checklist) — the checklist core integrations are held to, covering setup, entity naming, documentation, typing and test coverage.

**This is a self-assessment, not an awarded tier.** The quality scale is a programme for integrations that ship inside Home Assistant Core; a custom/HACS integration like this one is not eligible for an official rating, and no tier is declared in `manifest.json`. The badge reports our own audit against the published rules, so you can see what has and hasn't been done rather than take "custom integration" on trust.

**Bronze — all 17 applicable rules pass.** `config_flow.py` carries 100% test coverage, entities are uniquely identified and named through translations, the coordinator lives on `entry.runtime_data`, actions register at startup and raise rather than fail silently, and the connection is tested before setup completes. Three Bronze rules don't apply: `brands` (custom integrations can't be listed in the Home Assistant brands repository), and `docs-triggers` / `docs-conditions` (this integration provides none).

**Silver — all 9 applicable rules pass.** The config entry unloads cleanly, the coordinator logs an outage once rather than every cycle, actions raise a translated error when the work fails instead of logging and returning, entities that have lost their data source report *unavailable*, `PARALLEL_UPDATES` is declared, and test coverage sits at 96% against the required 95%. `reauthentication-flow` doesn't apply: there is no primary credential to re-authenticate — OpenWeatherMap is optional and the integration runs fully without it.

**Gold — all applicable rules pass.** Each array is its own device, a diagnostics download is available from the integration page, the whole wizard can be re-run against an existing entry via **Reconfigure**, devices for arrays you stop measuring are cleaned up (and can be deleted by hand), problems surface as repair issues, entity names and icons come from translations, and the docs carry examples, troubleshooting and a known-limitations list.

One Gold rule doesn't apply. `dynamic-devices` asks that devices discovered after setup be added automatically — but an array here only becomes a device once you tell the integration *which sensor measures it*, which cannot be inferred. A new Solcast rooftop appearing in the base integration therefore can't produce a device on its own; mapping it in the sites step does, and that reloads the entry.

**Platinum — all three rules pass, one of them with an asterisk.** `strict-typing` is met outright: `mypy --strict` is clean across the package and a `py.typed` marker ships with it. `async-dependency` and `inject-websession` are met in substance — the HTTP clients are `aiohttp` with no blocking I/O anywhere, and every call site injects Home Assistant's shared session (`async_get_clientsession(hass)`, in both the coordinator and the config flow's connection test) rather than opening its own.

The asterisk is architectural: those two rules assume the API code lives in a **separate published library** declared in `manifest.json` `requirements`, and here it lives in-component as `solcast_api.py`. That split is deliberate. The rule exists so Home Assistant Core can version a dependency independently of the integration that uses it; this integration ships as one unit through HACS, and the "client" is ~260 lines of two thin read-only wrappers over one OpenWeatherMap endpoint and one Open-Meteo endpoint. Splitting it would buy a second repository, a second release cadence and a version-compatibility surface between them, in exchange for nothing a user would notice.

### Where entities read *unavailable* vs *unknown*

The two are not interchangeable, and the distinction is deliberate:

- **Unavailable** means there is no source to read. *Weather Temperature* and *Cloud Cover* go unavailable when no weather source is enabled or a fetch came back empty; *MPPT DC Voltage (max)* goes unavailable when no per-string DC sensors are configured.
- **Unknown** means the source is fine but the value hasn't been measured yet — a per-array sensor before the first half-hour cycle completes, or a **Tuned Tilt** whose fit couldn't pin the tilt down. Tuned Tilt is deliberately *not* marked unavailable in that case: Home Assistant hides the attributes of an unavailable entity, and those attributes carry the reason and the tilt the fit produced.

---

## License

Apache-2.0 — see [LICENSE](LICENSE).
