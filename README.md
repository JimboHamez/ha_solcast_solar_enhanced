# Solcast Solar Enhanced

[![hacs_badge](https://img.shields.io/badge/HACS-Default-41BDF5.svg?style=for-the-badge)](https://hacs.xyz/)
![GitHub Release](https://img.shields.io/github/v/release/JimboHamez/ha_solcast_solar_enhanced?style=for-the-badge)
[![Installs](https://img.shields.io/badge/dynamic/json?color=41BDF5&style=for-the-badge&logo=home-assistant&label=installs&cacheSeconds=15600&url=https://analytics.home-assistant.io/custom_integrations.json&query=$.solcast_solar_enhanced.total)](https://analytics.home-assistant.io/custom_integrations.json)
![GitHub License](https://img.shields.io/github/license/JimboHamez/ha_solcast_solar_enhanced?style=for-the-badge)
![GitHub commit activity](https://img.shields.io/github/commit-activity/y/JimboHamez/ha_solcast_solar_enhanced?style=for-the-badge)
![Maintenance](https://img.shields.io/maintenance/yes/2026?style=for-the-badge)
[![HA quality scale](https://img.shields.io/badge/HA%20quality%20scale-gold-CFB53B?style=for-the-badge)](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/quality-scale.md#home-assistant-quality-scale)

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
  - [Generation / export sensors](#2-generation--export-sensors)
  - [History storage](#3-history-storage)
  - [Weather & irradiance](#4-weather--irradiance-open-meteo--keyless-on-by-default)
- [Installation](#installation)
  - [HACS or Marketplace](#hacs-or-marketplace-recommended)
  - [Manual](#manual)
  - [Removing the integration](#removing-the-integration)
- [Configuration](#configuration)
- [How it works](#how-it-works)
  - [Solcast PV Forecast's own automatic dampening](#solcast-pv-forecasts-own-automatic-dampening)
- [Documentation](#documentation)
- [Roadmap](#roadmap)
- [Compatibility](#compatibility)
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
- **The grid export limit on [Step 5](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/configuration.md#step-5--pv-tuning--dampening) is no longer ignored after a fresh Solcast PV Forecast install.** Solcast PV Forecast stores a site export limit of 0 until you set one there, and that 0 used to win, so tuning and dampening could no longer tell an export cap from shading. A 0 there now counts as not set. A limit above 0 there still takes precedence.
- **A repair issue when Solcast PV Forecast's automatic dampening blocks ours.** While it's on, Solcast PV Forecast refuses dampening from any other integration. The repair issue explains how to choose, and once you turn it off there this integration sends its factors at its next half-hourly update. The README also [lists the Solcast PV Forecast versions this integration is checked against](#compatibility).
- **Inputs suggested on first setup.** The Energy dashboard's solar and grid sensors, and a Fronius inverter's MPPT sensors, pre-fill [Step 1](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/configuration.md#step-1--site--system) when you add the integration. Tariff and daily meters are traced back to the sensor they meter, or left empty. Options and Reconfigure never pre-fill.
- **Export-hold step counts (record-only).** Two optional inputs on Step 1, grid power and generation power, let each half-hour count generation steps and how many the grid absorbed, which is how an inverter following the house under an export limit looks, plus cuts, where generation fell and the grid made up the difference. Nothing reads them yet.
- **Fixed for three or more trackers and for unequal strings** ([issue #109](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/109)). The voltage model now judges every tracker, per inverter, and trains when the strings have different lengths. It used to stop at two trackers and never train on unequal strings.
- **Less work on Home Assistant's event loop.** Each half-hour's sample processing now runs in the background.
- **No deprecation warning about this integration's device on Home Assistant 2026.12.** The main device is now registered the way 2026.12 expects; the old way stops working in 2027.12. Your devices, entities and history are unchanged.
- **Docs:** [reading the history store yourself](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/configuration.md#step-2--storage), and why off-MPP minutes show at dawn and dusk ([known limitations](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/troubleshooting.md#known-limitations)).

> **Coming in 1.17.0: the database compacts itself.** If your store still writes both formats (you upgraded from 1.14.0 or earlier and haven't run [`compact_database`](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/entities-and-actions.md#services)), 1.17.0 compacts it at the restart that installs it, after the same check `compact_database` makes: the last seven days must agree in both formats. If they don't, it stays as it is and logs why. To compact now, run the `compact_database` action. After compacting, going back to 1.14.0 needs [`tools/downgrade_v2.py`](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/tools.md#going-back-to-an-older-version).

**Upgrading from 1.15.0?** Drop-in on Home Assistant 2026.8.0 or later; no Solcast base update is needed. Your settings, history and entities carry over. The new columns are added at start-up without a migration, and going back to 1.15.0 leaves them in place, unread. From any 1.16.0 beta nothing in the database changes.

[CHANGELOG](CHANGELOG.md#1160---2026-12-11) · [release notes](https://github.com/JimboHamez/ha_solcast_solar_enhanced/releases/tag/v1.16.0) · [earlier releases](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/release-history.md)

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

**Check it's working** after setup: the **Cloud Cover** sensor should show a real percentage and the repair issue (if any) should be gone. To make tuning useful on day one rather than waiting for fresh data, backfill irradiance onto your existing history with `tools/backfill_irradiance.py` (see [Standalone tools](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/tools.md#standalone-tools)).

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

Go to **Settings → Devices & Services → Add Integration → Solcast Solar Enhanced**. The wizard has 5 steps, and a 6th appears only when more than one Solcast site is detected:

1. **Site & System:** where the panels are and how they face, and the sensors that measure generation and export. On first setup these are pre-filled from the Energy dashboard, and from a Fronius inverter's MPPT sensors, where Home Assistant already knows them. Optional inverter sensors add record-only measurements.
2. **Storage:** the built-in history database, on by default.
3. **Weather & Irradiance:** Open-Meteo, keyless and on by default. OpenWeatherMap is optional.
4. **Battery Storage:** optional, and display-only for now.
5. **PV Tuning & Dampening:** daily tilt tuning, the six-hourly dampening push, the clear-sky gate and your grid export limit.
6. **Per-site sensor mapping** (multi-site only): how your arrays are metered, and which sensor measures each.

Every field, its default and a screenshot of each page are in the [configuration reference](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/configuration.md). To change settings later, use the integration's **Configure**, or **Reconfigure** to run the whole wizard again.

---

## How it works

- **PV tuning** runs daily: it searches for the panel tilt that best explains your clear-sky generation, holding azimuth at your configured value, and reports it on the **Tuned Panel Tilt** sensor. How many records it needs:
  - **10 to run.** A run needs at least 10 usable clear-sky half hours that carry Open-Meteo irradiance and are not clipped or export-capped. It uses the most recent 2,000.
  - **No fixed number to report a tilt.** A tilt is shown only when the fit actually pins it down. That depends on how tight the fit is, not on how many records there are, so Tuned Tilt can read *unknown* for weeks or months on a real roof (see [Known limitations](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/troubleshooting.md#known-limitations)). The attributes always show the tilt the fit produced and why it was withheld.
  - **50 for the orientation warning.** The repair issue for a tuned tilt that disagrees with Solcast needs at least 50 records in the run, as well as a tilt that was pinned down.

  Clear-sky half-hours are selected by a measured **clearness index** (`Kt = GHI ÷ clear-sky GHI`) when Open-Meteo is on — avoiding total cloud %'s habit of rejecting genuinely clear slots that had harmless high/mid cloud (in cloudy winters that gate can reject *every* clear record, starving the optimiser). Backfilling irradiance with [`tools/backfill_irradiance.py`](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/tools.md#backfill-irradiance) lets existing history count straight away.
- **Adaptive dampening** compares your actual output to the forecast across a seasonal day-of-year window (28 days back, 14 forward), weighting each record by how clear the sky was and how close the sun was to the same position. It starts at a neutral no-op and ramps toward the measured correction as data builds, then pushes 48 half-hourly factors to Solcast via `set_dampening`, one set per Solcast site. The base integration's own dampening factors are never read into this — the correction is learned purely from your history.
- **Curtailment** — when your inverter is export-limited, that capped output is detected and handled so it doesn't look like shading: tuning excludes it, and dampening limits the forecast to what could have been exported, so a capped half hour counts as neutral rather than as shading.

Full detail — the confidence model, the weighting maths, convergence timelines by climate, and design decisions — lives in the [design document](DESIGN_DOCUMENT.md).

### Solcast PV Forecast's own automatic dampening

Solcast PV Forecast has a dampening model of its own, its **automatic dampening** option. The two don't run together. While it's on, Solcast PV Forecast refuses dampening from any other integration, so the factors this integration measures from your own history never reach your forecast.

When this integration finds it on, it skips its push and raises a **repair issue** that says so, instead of failing quietly. Choose what to do:

- **To use this integration's dampening,** turn automatic dampening off in Solcast PV Forecast's options. That empties its dampening table, so this integration sends its factors at its next half-hourly update rather than waiting for the six-hourly run, and the repair issue clears.
- **To keep Solcast PV Forecast's,** turn **Auto dampening** off in this integration's [Step 5](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/configuration.md#step-5--pv-tuning--dampening). The repair issue clears, and history and tuning carry on as before. The dampening calculation stops along with the push, so the dampening and shading-factor sensors have nothing new to show.
- **To compare the two,** leave **Auto dampening** on here and turn on **Shadow mode** in the same step. This integration keeps calculating its factors and updating its sensors, but sends nothing, and the repair issue clears.

**Shadow mode doesn't remove factors already sent.** If this integration was pushing before, Solcast PV Forecast keeps using the last set while its automatic dampening is off. To clear them, call `solcast_solar.set_dampening` with 24 factors of `1.0` and no site. That also sets its hourly values to `1.0`, so note down any you set by hand first. With automatic dampening on there's nothing to clear: its own factors override ours.

Which Solcast PV Forecast versions this integration is checked against is listed under [Compatibility](#compatibility).

---

## Documentation

This README covers getting started. The guides in [`docs/`](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/README.md) cover the rest:

<a id="sensors"></a><a id="services"></a><a id="examples"></a><a id="troubleshooting"></a><a id="known-limitations"></a><a id="standalone-tools"></a><a id="going-back-to-an-older-version"></a><a id="backfill-irradiance"></a><a id="home-assistant-quality-scale"></a>

| Guide | What's in it |
|---|---|
| [Configuration reference](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/configuration.md) | Every field of the setup wizard with its default, and how multi-array systems are metered |
| [Entities and actions](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/entities-and-actions.md) | Every sensor and per-array sensor, the actions, and when a sensor reads *unavailable* or *unknown* |
| [Examples](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/examples.md) | Automations and checks: run a heavy load when the forecast is trusted, re-tune after a change, see the dampening in effect, debug logging |
| [Troubleshooting and known limitations](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/troubleshooting.md) | The diagnostics download, common problems, the base integration's granular dampening setting, and what this integration can't do |
| [Sharing data in an issue](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/sharing-data.md) | What to send with a problem report, how to anonymise it, and an issue template |
| [Standalone tools](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/tools.md) | Tuning outside Home Assistant, backfilling irradiance, and going back to an older version |
| [Release history](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/release-history.md) | What each earlier release brought |
| [Home Assistant quality scale](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/quality-scale.md) | How the integration measures up against Home Assistant's quality checklist |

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

**Solcast PV Forecast versions.** This integration relies on four parts of Solcast PV Forecast: its rooftop sensors, to find your sites; the detailed forecast on its forecast sensor; the undampened forecast from its `query_forecast_data` action; and its `set_dampening` action, with the per-site dampening file behind it. Each release from 4.5.2 to 4.7.0 has been checked against those four, and the maintainer's own system runs 4.5.2. A later release will usually work too, but it hasn't been checked until it's listed here. A daily check runs against the newest Solcast PV Forecast release and flags any change to those four parts. If dampening stops landing after you update Solcast PV Forecast, see [Troubleshooting](https://github.com/JimboHamez/ha_solcast_solar_enhanced/blob/main/docs/troubleshooting.md#troubleshooting) and open an issue.

Features Solcast PV Forecast adds that overlap this integration aren't supported alongside it. Its automatic dampening is one: see [Solcast PV Forecast's own automatic dampening](#solcast-pv-forecasts-own-automatic-dampening).

---

## License

Apache-2.0 — see [LICENSE](LICENSE).
