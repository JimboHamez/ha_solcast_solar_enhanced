# Solcast Solar Enhanced — Design Document

**A companion integration for BJReplay/ha-solcast-solar**
**Version 1.17 — June 2026**

---

## Overview

This document describes the `solcast_solar_enhanced` integration and the design thinking behind it. It is a **standalone companion** to [BJReplay/ha-solcast-solar](https://github.com/BJReplay/ha-solcast-solar) — it installs alongside the base integration and depends on it, but is built and versioned independently rather than merged into it.

It adds four capabilities:

1. **Built-in SQLite storage** of PV power, forecasts, solar position, weather and battery data — a single zero-config file via the stdlib `sqlite3` module (no server, no credentials, no extra dependency).
2. **Automatic Rooftop PV Tuning** — tilt/azimuth optimisation via a numpy grid search (no scipy), based on Solcast SDK notebook 3.4.
3. **Adaptive Shading Dampening** — quality-weighted dampening computed purely from stored actual-vs-forecast history (it never reads the base integration's own dampening factors), ramping from a neutral no-op toward the measured ratio as data accumulates, based on Solcast SDK notebook 3.4b.
4. **Short-horizon forecast confidence** (v1.10.0b1) — a load-scheduling *decision aid* scoring how well recent measured output tracks the forecast; advisory only, never a rival forecast. See [Feature 7](#feature-7--short-horizon-forecast-confidence-load-scheduling-aid).

The original **Short-range Forecast *Correction*** was designed and **dropped**, then re-scoped into capability 4 — see [Feature 4](#feature-4--short-range-forecast-correction-dropped--re-scoped-as-feature-7).

The integration runs standalone, reading all Solcast data from the base coordinator (**zero additional Solcast API calls**) and pushing improved dampening back via the base `set_dampening` service.

### Why this exists — Solcast discontinued hobbyist PV tuning

Solcast [discontinued PV Tuning for free accounts](https://kb.solcast.com.au/pv-tuning-discontinued): home users can no longer POST measured generation back to Solcast to tune forecasts (site-measurement tuning is now a commercial tier).

This enhancement restores that on-device: it banks actual-vs-forecast history locally and computes its own tuning and dampening, never depending on Solcast's server-side tuning. Because it also folds in signals the old hobbyist tuning never had — local cloud cover (clear-sky filter), per-site geometry, multi-array DC apportionment, and export-curtailment handling — the result should be *more accurate* than the discontinued service, not a like-for-like replacement.

---

## Architecture

### File structure

```
solcast_solar_enhanced/
├── __init__.py              Integration setup, service registration
├── manifest.json            HA integration metadata
├── config_flow.py           6-step setup wizard + options + reconfigure flows
├── const.py                 All constants
├── coordinator.py           DataUpdateCoordinator — orchestrates everything
├── diagnostics.py           Downloadable diagnostics (redacts key + coordinates)
├── entity.py                Base entity classes (unique id, devices, restore)
├── sqlite_store.py          Built-in stdlib sqlite3 store (executor jobs, WAL)
├── pv_tuning.py             Tilt/azimuth optimisation (numpy grid search)
├── shading_dampening.py     Quality-weighted dampening calculation
├── solcast_api.py           OWM client only (no Solcast API calls)
├── load_advisory.py         Short-horizon forecast-confidence (item 3 load aid)
├── models.py                TypedDict shapes for records, results and site config
├── sensor.py                16 property-wide sensors + one per configured array
├── services.yaml            Service definitions
└── translations/            UI strings (11 languages)
```

### Data flow

```
base solcast_solar coordinator
        │  reads forecast + estimated actuals (no API call)
        ▼
solcast_solar_enhanced coordinator
        ├── read pv_actual     inverter sensor → avg kW (energy counter or power)
        ├── read pv_export     inverter/grid sensor → avg kW
        ├── read battery       battery sensor (falls back to raw sensor)
        ├── read per-site      multi-site: per-array kW (DC-ratio apportionment)
        ├── fetch OWM weather  (optional: temp °C, clouds 0–100, description)
        ├── fetch Open-Meteo   (keyless, default-on: plane GHI/DNI/DHI + clouds, half-hour mean over the period)
        ├── persist records    to SQLite ('_total' + one row per site, incl. ghi/dni/dhi)
        ├── run PV tuning      numpy grid search (daily, executor thread; per-site)
        ├── compute dampening  quality-weighted DB ratio blended toward neutral 1.0
        └── push dampening     → base set_dampening service (per-site)
```

All forecast data is read in-process from the base integration — its `detailedForecast` sensor attributes, plus a legacy `hass.data["solcast_solar"]` dict on pre-4.6.0 bases — so the external HTTP calls added are the keyless **Open-Meteo** irradiance fetch (default-on) and the optional **OpenWeatherMap** weather fetch. The codebase requires HA 2026.8.0+ and is tested against current HA (2026.10.0), with ruff and strict mypy clean, follows the current `OptionsFlow` pattern, wraps setup in `ConfigEntryNotReady` and updates in `UpdateFailed`, and uses `DeviceEntryType.SERVICE`.

---

## PV Sensor Input

`pv_actual`, `pv_export` and `battery_charge` must represent the **average power over each 30-minute period**, because Solcast's `pv_estimate` is itself a half-hourly average — the dampening ratio `total_pv / pv_estimate` is only meaningful when both sides are the same time-averaged quantity.

The integration reads the inverter's sensors directly. `_read_pv_value` (see [Feature 5](#feature-5--pv-sensor-input-modes-power-vs-energy-counter)) supports two input families with `auto` detection from unit and `state_class`:

- **Cumulative energy counter (recommended)** — `Wh`/`kWh`/`MWh`, `total_increasing`. The period average is the energy delta over the actual elapsed time (`ΔkWh / hours`) — the energy-equivalent average that matches Solcast, robust to polling drift, and free of the reset race an external averaging window introduces.
- **Power sensor** — `W`/`kW`, instantaneous or already-averaged; used directly. A legacy HA Statistics `mean_linear` sensor still works under this mode but is no longer recommended.

The DB column is named `pv_actual` (Solcast SDK terminology); the stored value is a 30-minute average power in kW. UI labels use `pv_power`.

**Safety defaults** — all three reads store `0.0` (debug-logged) when the entity is unconfigured, unavailable/unknown, not-yet-computed, or non-numeric; negative values are clamped to `0.0`. Battery prefers the averaged sensor, falling back to the raw net/separate sensor. Its signed sensors are read with the sign kept and converted from W by unit; `battery_reverse_sign` flips them **before** the clamp, so discharge never counts as charge (1.15.0b1, discussion #104). The charge-only sensor may be power or a charge-energy counter, read like the PV inputs.

---

## Feature 1 — Built-in SQLite Database Storage

Persists historical PV data alongside solar position, weather and battery state for the dampening and tuning calculations. Zero-config and on by default: a single `config/solcast_solar_enhanced.db` file via stdlib `sqlite3`.

> **Storage history.** v1.0.0 shipped a MySQL backend; v1.5.0 removed it — the integration is now SQLite-only. To carry forward MySQL history, export it to CSV before upgrading; otherwise the store starts fresh.

### Implementation

`SqliteStore` runs every call via `async_add_executor_job` under a serialising lock, in WAL mode (`synchronous=NORMAL`). The core schema is created complete on first run (so the `site` and `battery_charge` columns are always present); writes use `INSERT OR IGNORE` on `(period_end_epoch, site)`. Schema evolution is additive only: the per-MPPT `dc_*` columns (v1.6.8), the `ghi`/`dni`/`dhi` irradiance columns, the `dc_vmed*`/`dc_imed*` operating-point medians, `pv_estimate_undampened`, `pv_export_max` and the curtailment-capture columns are `ALTER TABLE`d into older DBs (`_ensure_columns`), backfilled to `0`, or to `-1` for the columns where 0 is a real value.

A new column must be declared in **three** places — `CREATE_TABLE_SQL`, `_ADDED_COLUMNS` and `_INSERT_COLUMNS`/`_row_values` — plus its key on `models.StoreRecord`, and appended *last* in `CREATE_TABLE_SQL` so a fresh database's physical column order matches an upgraded one's. Missing the `CREATE` half is silent, because `_ensure_columns` runs immediately after `CREATE TABLE` on a new database and quietly repairs it; `tests/test_sqlite_store.py` pins the three lists against each other so the drift fails the build instead (the same file pins `StoreRecord` to `_INSERT_COLUMNS`).

One-time **data repairs** (not schema changes) are gated by `PRAGMA user_version`, so they run silently once and no-op thereafter. v1 recomputes the solar `azimuth` column for rows written before the hour-angle wrap fix — reconstructable in place from each row's `period_end_epoch` + site lat/lon, rewriting only rows whose value actually moved (to spare SD-card wear).

### Database schema

```sql
CREATE TABLE solcast_data (
  "index"          INTEGER PRIMARY KEY AUTOINCREMENT,
  period_end       TEXT NOT NULL,
  period_end_epoch INTEGER NOT NULL,
  period_start     TEXT NOT NULL,
  site             TEXT NOT NULL DEFAULT '_total', -- Solcast resource_id, or '_total' aggregate
  pv_actual        REAL NOT NULL,                  -- 30-min avg generation (kW)
  pv_export        REAL NOT NULL DEFAULT 0,        -- 30-min avg export (kW)
  pv_export_max    REAL NOT NULL DEFAULT 0,        -- 30-min PEAK export (kW) — curtailment detector
  pv_estimate      REAL NOT NULL,                  -- from Solcast via base integration
  pv_estimate10    REAL NOT NULL,                  -- Solcast p10
  pv_estimate90    REAL NOT NULL,                  -- Solcast p90
  azimuth          REAL NOT NULL,                  -- solar azimuth at period midpoint (°)
  zenith           REAL NOT NULL,                  -- solar zenith at period midpoint (°)
  temp             REAL NOT NULL,                  -- OWM temperature (°C)
  clouds           INTEGER NOT NULL,               -- OWM cloud cover (0–100)
  description      TEXT NOT NULL,                  -- OWM weather description
  battery_charge   REAL NOT NULL DEFAULT 0,        -- 30-min avg battery charge (kW)
  dc_voltage1      REAL NOT NULL DEFAULT 0,        -- MPPT 1 DC voltage, slot max (V)
  dc_current1      REAL NOT NULL DEFAULT 0,        -- MPPT 1 DC current, slot min (A)
  dc_voltage2      REAL NOT NULL DEFAULT 0,        -- MPPT 2 DC voltage, slot max (V)
  dc_current2      REAL NOT NULL DEFAULT 0,        -- MPPT 2 DC current, slot min (A)
  ghi              REAL NOT NULL DEFAULT 0,        -- Open-Meteo global horizontal irradiance (W/m²)
  dni              REAL NOT NULL DEFAULT 0,        -- Open-Meteo direct normal irradiance (W/m²)
  dhi              REAL NOT NULL DEFAULT 0,        -- Open-Meteo diffuse horizontal irradiance (W/m²)
  dc_vmed1         REAL NOT NULL DEFAULT 0,        -- MPPT 1 DC voltage, slot median (operating point, V)
  dc_vmed2         REAL NOT NULL DEFAULT 0,        -- MPPT 2 DC voltage, slot median (operating point, V)
  dc_imed1         REAL NOT NULL DEFAULT 0,        -- MPPT 1 DC current, slot median (operating point, A)
  dc_imed2         REAL NOT NULL DEFAULT 0,        -- MPPT 2 DC current, slot median (operating point, A)
  pv_estimate_undampened REAL NOT NULL DEFAULT 0,  -- base forecast before our pushed dampening (kW); 0 = unavailable
  grid_v_max       REAL NOT NULL DEFAULT 0,        -- grid voltage, slot max (V); 0 = unknown
  grid_v_med       REAL NOT NULL DEFAULT 0,        -- grid voltage, slot median (V); 0 = unknown
  inverter_temp_max REAL NOT NULL DEFAULT 0,       -- inverter temperature, slot max; 0 = unknown
  inverter_limited REAL NOT NULL DEFAULT -1,       -- share of the slot the "limited" input was on (0-1); -1 = unknown
  export_limit     REAL NOT NULL DEFAULT -1,       -- export limit in force (kW); -1 = none configured / unknown
  dc_offmpp_min    REAL NOT NULL DEFAULT -1,       -- minutes every tracker on the inverter was off-MPP at once; -1 = unknown
  UNIQUE(period_end_epoch, site)
);
```

The `dc_*` voltage/current pairs (`dc_voltage1/2`, `dc_current1/2`) are kept **per-tracker** (not aggregated, up to `MAX_MPPT_TRACKERS = 2`) so a future per-string `Vmp`-band calibrator can learn each string; per-site rows carry that site's trackers, `_total` the property-wide ones. They are forward-only (not reconstructable on older rows). See the [curtailment roadmap](#curtailment-aware-actualforecast-filtering-dc-telemetry-off-mpp-detection).

The `dc_vmed1/2` columns add the per-tracker **median operating voltage** over the slot — a second reduction of the *same* per-second recorder series the curtailment capture reads (`_interval_median` vs the max-V/min-I `_interval_extreme`). Where max-V/min-I is the off-MPP excursion (curtailment), the median is "where the MPP actually sat" — the voltage that distinguishes **uniform dimming** (holds near Vmp) from a **bypass/partial shadow** (collapses). This is forward-only groundwork for a per-site **shading-mechanism classifier** (validated manually in `analysis/session-2026-06-28-vi-shading-mechanism.md`); nothing consumes the columns yet, and only string-inverter sites with per-MPPT DC voltage sensors populate them (optimiser/microinverter strings have no physical Vmp signal — SolarEdge regulates string voltage, microinverters expose no DC string).

The `dc_imed1/2` columns complete that pair with the per-tracker **median operating current**. `dc_current1/2` above is the interval *minimum* — deliberately, to catch the most-throttled instant for curtailment — and that statistic cannot double as a shading measure: one passing cloud inside the half hour pins the slot near zero, and the failure is worst at low sun, precisely where a shading signal is wanted. Measured on a live 74-day store, the minimum left **56 of 67 mornings with no usable 08:00 reading**, while a median reducer over the same per-second series recovered them. With both medians present the mechanism reads directly: current down with voltage held at Vmp is a shadow line lying evenly across every module (a *linear* loss in unshaded area); voltage down as well is bypass-diode conduction (non-linear, and not representable by a multiplicative transmission factor). Forward-only — a minimum cannot be reconstructed into a median — so history starts at upgrade, and nothing consumes the columns yet.

**`_total` tracker fallback.** The property-wide row's DC capture reads the flat single-inverter `CONF_MPPT*` keys, which the sites step clears when a multi-array config is saved (each array then maps its own trackers). `_property_mppt_list` therefore falls back to the configured arrays' trackers, truncated to `MAX_MPPT_TRACKERS`; without it the `_total` row's DC columns are written once at setup and then stay zero forever on every multi-array install, while the per-site rows fill normally. The gap was invisible on the **MPPT DC** diagnostic sensor because its `max_voltage` already spanned the per-site trackers.

**Inverter-side curtailment capture (record-only, issue #109).** Six columns record what the inverter saw and did each slot, so a later consumer can keep curtailed rows out of tuning and dampening. Nothing reads them yet.
- `grid_v_max` / `grid_v_med`, `inverter_temp_max`: optional inputs reduced over the same batched recorder query as the DC series.
- `inverter_limited`: the time-weighted share of the slot an optional binary sensor was on. Time `unknown`/`unavailable` is left out of the denominator.
- `export_limit`: the limit in force (`_resolve_export_limit`, the same source tuning and dampening use). It is stamped `-1` while 0 still means "no limit". A dynamic limit will need a real 0.
- `dc_offmpp_min`: the minutes every tracker on an inverter was off-MPP **in the same sample**: voltage above `OFFMPP_VOLTAGE_RATIO` (1.08) × reference and current below `OFFMPP_CURRENT_RATIO` (0.3) × reference. The series are walked on one merged timeline, each value held until the next. Runs under `OFFMPP_MIN_RUN_S` (60 s) are dropped as MPPT scans.
  - **Why same-sample.** The per-slot `dc_voltage*` max and `dc_current*` min can come from different moments. On guiguan's 19 Oct trace, the 13:00 slot paired a 9.9 kW clipping burst (306 V at 13.6 A) with a cloud stretch (2.4 A at Vmp), and the separate reducers read it as curtailment. The same-sample test gives 0 there, and 13.3 / 4.6 minutes on the real event against 13.2 / 3.9 minutes of actual hold.
  - **Reference.** The slot's median, tightened by the last healthy slot's median (lower voltage, higher current) when that is under `OFFMPP_REF_MAX_AGE_S` (2 h) old. The slot median alone fails on a fully curtailed slot, whose median *is* the parked point. A slot off-MPP for half or more never becomes the reference. References live in memory, so a restart falls back to the slot median until the next healthy slot.
  - **Tracker set.** An inverter is a site group: its own trackers plus every apportioned string's, untruncated. Each per-site row carries its inverter's minutes, and `_total` carries the worst inverter's.
  - **Units.** Minutes, to two decimals. v2 stores the value ×100 (0.01 min), so a raw `slot_site` value of 1752 is 17.52 minutes. `slot_rows`, and every `SqliteStore` read through it, returns minutes. A reporter reading the raw table took it for seconds (issue #109), which is why the README's storage section now points readers at the view.
  - **Dawn and dusk register minutes.** Before the inverter starts tracking and after it stops, every tracker sits near open circuit with almost no current, so the same-sample test passes. The first or last lit slot is non-zero on most days, at output well under 1 kW (issue #109). The capture keeps these on purpose. A power or irradiance floor would also hide a real hold at low output, and those slots still feed their own low-sun dampening factors, so they can't simply be dropped either. The consumer has to require material output in the slot.
  - **Known limit: dawn start-up.** The inverter holds the strings near open circuit while it starts. When that is a minority of the first tracking slot, it registers as off-MPP minutes. The capture stays raw on purpose. The consumer should require material output (a forecast or sun-elevation floor) before excluding a row, with thresholds calibrated on live record-only data.

The three irradiance columns (`ghi`/`dni`/`dhi`) are the plane-of-array inputs for transposition-based PV tuning, collected from **Open-Meteo** (keyless). Open-Meteo's `minutely_15` radiation is a *preceding-15-minute mean* (timestamp = end of interval), so the stored value is the **half-hour mean** over `[period_start, period_end)` — the two samples at `period_end − 15 min` and `period_end` averaged (`async_get_interval`) — which matches `pv_actual` (also a half-hour average) instead of a single point sample biased toward one half of the period. Unlike the `dc_*` columns they **are** reconstructable on older rows — from each row's `period_end_epoch` + site lat/lon against Open-Meteo's historical archive — so `tools/backfill_irradiance.py` can fill them in one pass instead of waiting for fresh collection. Its default source is the historical-forecast API's `minutely_15` series, reduced exactly as the live loop reduces it. Measured against what the live loop stored on a Melbourne install (277 slots, 9–21 Nov 2026), its GHI mean absolute error was 54 W/m² (bias −17.5 on a 468 W/m² mean, lowest at zero time shift), against 87 W/m² for the ERA5 hourly archive interpolated to the midpoint (`--source archive`). Neither reproduces the stored value exactly: live stored the model run current at the time.

A slot whose own request failed is stored with GHI = DNI = DHI = 0, and from 1.16.0b1.dev5 with unknown clouds/temp (100% / 0 °C) when Open-Meteo is the weather source, rather than the previous reading. Each live request carries two days of past data, so the coordinator fills any such daylight slot from the last 48 hours on the next successful cycle at no extra request cost. The fill is guarded on the row still reading zero irradiance, writes every schema present, and replaces clouds/temp only when OWM is not configured. A transient failure (timeout, connection error, 5xx) is retried once after 5 s first. Before this, a live store lost 128 daylight slots between June and November 2026, 88 of them on 13–18 Nov.

To browse the file, point the [sqlite-web add-on](https://github.com/hassio-addons/addon-sqlite-web) at it (WAL mode — leave the `-wal`/`-shm` sidecars in place).

### Schema v2 and the slot gate (1.15.0b3)

> Released in 1.15.0b3 after a private soak on dev builds 1–6 (1–6 Nov 2026), stable in 1.15.0.
> Every step can be reverted to 1.14.0 or 1.15.0b2: before compaction by reinstalling it, after
> compaction with `tools/downgrade_v2.py`.

**Why.** Empty night slots were over half the rows, and every property-wide value
(sun position, weather, irradiance, export, curtailment inputs) was copied onto each
array's row. Schema v2 stores each value once and as a small integer: measured on the
1 Nov 2026 store, the file goes from 4.25 MB to **0.59 MB (14%)**, about 1.6 MB a year.

**Tables.** `sites (site_id, resource_id)` with `0 = '_total'`; `slot_property`, one row
per slot keyed on `period_end_epoch`; `slot_site`, one row per slot per array, keyed on
`(period_end_epoch, site_id)` `WITHOUT ROWID`. The `slot_rows` view joins them under the
legacy column names and units, and every query in `SqliteStore` reads it (via
`_source`), so the estimators did not change. `period_start` (nothing read it),
`description` (nothing read it) and the `"index"` rowid are gone.

**Scaled integers.** Each v2 column is declared once, as
`(name, read type, default, scale)` in `V2_PROPERTY_COLUMNS` / `V2_SITE_COLUMNS`; the
`CREATE`, the `ALTER` pass, the insert, the migration copy and the view are generated
from those lists. Values are stored as `round(value × scale)`, half away from zero to
match SQLite's `ROUND`, so a dual-written row and a migrated row hold the same integer.

| Quantity | Scale | Stored unit |
|---|---|---|
| Power: `pv_*`, `pv_export*`, `battery_charge`, `export_limit` | ×1000 | W |
| Voltage: `dc_voltage*`, `dc_vmed*`, `grid_v_*` | ×10 | 0.1 V |
| Current: `dc_current*`, `dc_imed*` | ×100 | 0.01 A |
| Angles: `zenith`, `azimuth` | ×100 | 0.01° |
| Irradiance: `ghi`, `dni`, `dhi` | ×10 | 0.1 W/m² |
| Temperature: `temp`, `inverter_temp_max` | ×10 | 0.1 °C |
| Fractions: `inverter_limited`, `vratio_*` | ×1000 | 0.001 |
| Minutes: `dc_offmpp_min` | ×100 | 0.01 min |
| Seconds, counts, flags | ×1 | — |

Irradiance is ×10 rather than whole W/m² because Open-Meteo's half-hour value is the
mean of two integers: x.5 is common, and rounding it flipped rows on the Kt threshold.
The `-1` "unknown" sentinel survives every scale, but only on the columns whose
default is unknown; those are all non-negative when known, so no real value can round
onto it. Temperature can be negative and has no sentinel, so -0.1 °C reads back as
-0.1. Against the legacy table, reads differ only by rows below the stored precision:
14 dawn rows under 0.5 W and two rows within 0.02 W/m² of the Kt threshold, out of
about 1,500.

**Lifecycle (`PRAGMA user_version`).**

| Version | Meaning |
|---|---|
| 0–1 | Legacy only (1 = azimuth repair done) |
| 2 | v2 tables plus the legacy table, **both written** (the soak) |
| 3 | Compacted: no legacy table, either dropped on request or never created (a new file, 1.15.0b3.dev6) |
| > 3 | Written by a newer release (a downgrade): opened read-only (1.15.0b3.dev4) |

- *New file* (1.15.0b3.dev6): a file with no tables starts at **3**, the v2 tables and view only,
  created with the version in one transaction (`_create_compacted`). A new install has no history to
  protect, so dual-writing would only double the file. A file whose legacy table exists but is empty
  (an earlier release created it) starts at 2 and dual-writes, since that release may come back.
  1.14.0 or 1.15.0b2 on a new (or compacted) file creates its own empty legacy table. The next start
  then sees it, dual-writes and resyncs what that release wrote. Because 1.14.0 creates the table
  without the columns added in 1.15.0b2, `_connect` also runs `_ensure_columns` at 3 whenever a legacy
  table is present; without it every insert, v2 half included, rolled back (fixed in 1.15.0).
- *Migration 1 → 2* (`_migrate_v2`, from `async_migrate`, after the azimuth repair):
  pre-flight `PRAGMA quick_check` and free disk of at least twice the file, else stay
  on 1; `VACUUM INTO <db>.pre-v2.bak`; then one transaction creates, copies every
  non-empty slot, checks per-site row counts and output totals (to within rounding)
  and only then sets 2. Any error rolls it all back.
- *Dual-write*: each record goes to both schemas in one transaction. 1.14.0 or 1.15.0b2
  can be reinstalled at any point and finds a complete table; `tests/test_store_v2.py`
  runs both released store modules (frozen copies in `tests/fixtures`) against migrated,
  compacted and new files to prove it.
- *Resync*: on every start while a legacy table exists, every legacy slot v2 lacks is copied (`INSERT OR
  IGNORE`), which covers a spell on 1.14.0 or 1.15.0b2 and a `tools/import_history.py` run.
- *Compaction*: the `compact_database` action, user-triggered only. It refuses unless the
  last `COMPACT_VERIFY_DAYS` (7) agree per site in both schemas, then drops the legacy
  table, sets 3 and `VACUUM`s. The backup is deleted `BACKUP_KEEP_DAYS` (30) after.
- *Downgrade guard (1.15.0b3.dev4)*: a file above `SCHEMA_KNOWN` (3) was written by a
  newer release. HACS offers the last five releases, downgrades included, and has no way
  to force an upgrade path, so every release carries the whole migration chain and
  refuses what comes after it. The store opens read-only (nothing created, altered,
  migrated, pruned or recorded), the coordinator raises the `schema_too_new` repair
  issue, and dampening is not pushed: factors built from history this release can't
  read would be a neutral curve that undoes the newer release's push. Raise
  `SCHEMA_KNOWN` with every new layout; a test pins it. Releases before this guard
  can't be fixed, which is why compaction stays manual.
- *Back to 1.15.0b2 after compaction*: `tools/downgrade_v2.py` rebuilds the legacy table
  from the view and returns the file to 2. Lost: `description`, the measured
  `period_start`, precision below the scales, and the empty night rows never written.

**Adding a v2 column** is one entry in `V2_*_COLUMNS` plus its `StoreRecord` key; while
the soak lasts, a column that also exists in the legacy table still needs the legacy
three-list edit above.

#### Column reference

Generated from `V2_PROPERTY_COLUMNS` / `V2_SITE_COLUMNS`, and a test pins it to them.
**Scale** is what a value is multiplied by before it is stored as an integer, and the
view divides it back out. **Missing** is the default a slot gets when the value was
not measured, in the view's units. Where that is `−1`, 0 is a real reading; where it
is 0, a 0 can mean either, and the meaning column says which. Keys: `slot_property` on
`period_end_epoch`, `slot_site` on `(period_end_epoch, site_id)`, `sites` maps `site_id`
to the Solcast `resource_id`, with `0 = '_total'`.

| Column | Table | Scale | Missing | Meaning |
|---|---|---|---|---|
| `zenith` | property | ×100 | 0 | solar zenith at the slot midpoint (°) |
| `azimuth` | property | ×100 | 0 | solar azimuth at the slot midpoint (°) |
| `temp` | property | ×10 | 0 | air temperature (°C), OWM or Open-Meteo |
| `clouds` | property | ×1 | 100 | cloud cover (%); 100 when no weather source answered |
| `ghi` | property | ×10 | 0 | Open-Meteo global horizontal irradiance, half-hour mean (W/m²) |
| `dni` | property | ×10 | 0 | Open-Meteo direct normal irradiance, half-hour mean (W/m²) |
| `dhi` | property | ×10 | 0 | Open-Meteo diffuse horizontal irradiance, half-hour mean (W/m²) |
| `pv_export` | property | ×1000 | 0 | export, half-hour mean (kW) |
| `pv_export_max` | property | ×1000 | 0 | export, interval peak (kW); 0 = unknown |
| `battery_charge` | property | ×1000 | 0 | battery charge, half-hour mean (kW); display only |
| `grid_v_max` | property | ×10 | 0 | grid voltage, slot max (V); 0 = unknown |
| `grid_v_med` | property | ×10 | 0 | grid voltage, slot median (V); 0 = unknown |
| `inverter_temp_max` | property | ×10 | 0 | inverter temperature, slot max (°C); 0 = unknown |
| `inverter_limited` | property | ×1000 | −1 (unknown) | share of the slot the "limited" input was on (0–1) |
| `export_limit` | property | ×1000 | −1 (unknown) | export limit in force (kW) |
| `sky_dip_s` | property | ×1 | −1 (unknown) | gate: seconds every array dipped at once |
| `sky_dip_runs` | property | ×1 | −1 (unknown) | gate: separate sky-dip episodes |
| `export_pinned_s` | property | ×1 | −1 (unknown) | gate: seconds export sat in the limit's clipping band |
| `vexcess_s` | property | ×1 | −1 (unknown) | gate: steady seconds every tracker sat +5% above its learned Vmp |
| `vratio_p50` | property | ×1000 | −1 (unknown) | gate: median V ÷ model, lowest tracker |
| `vratio_p90` | property | ×1000 | −1 (unknown) | gate: p90 V ÷ model, lowest tracker |
| `sample_gap_s` | property | ×100 | −1 (unknown) | gate: median sample interval of the inputs (s) |
| `gate_flags` | property | ×1 | −1 (unknown) | gate: `GateFlag` bits (below) |
| `gen_steps` | property | ×1 | −1 (unknown) | steps: generation steps of at least 300 W between 30 s windows (compared every 5 s, one per 30 s) |
| `held_steps` | property | ×1 | −1 (unknown) | steps: those net power absorbed (an export hold) |
| `regulated_steps` | property | ×1 | −1 (unknown) | steps: held steps with every tracker's voltage moving against power |
| `cut_steps` | property | ×1 | −1 (unknown) | steps: unabsorbed drops with every tracker's voltage up ≥ 5% that the grid still carries a window later, judged against a window before any limiter overshoot |
| `pv_actual` | site | ×1000 | 0 | generation, half-hour mean (kW) |
| `pv_estimate` | site | ×1000 | 0 | Solcast forecast as `detailedForecast` shows it, dampened (kW) |
| `pv_estimate10` | site | ×1000 | 0 | Solcast p10 (kW) |
| `pv_estimate90` | site | ×1000 | 0 | Solcast p90 (kW) |
| `pv_estimate_undampened` | site | ×1000 | 0 | Solcast forecast before our pushed factors (kW); 0 = unavailable |
| `dc_voltage1` | site | ×10 | 0 | MPPT 1 DC voltage, slot max (V) |
| `dc_current1` | site | ×100 | 0 | MPPT 1 DC current, slot min (A) |
| `dc_voltage2` | site | ×10 | 0 | MPPT 2 DC voltage, slot max (V) |
| `dc_current2` | site | ×100 | 0 | MPPT 2 DC current, slot min (A) |
| `dc_vmed1` | site | ×10 | 0 | MPPT 1 DC voltage, slot median (V) |
| `dc_vmed2` | site | ×10 | 0 | MPPT 2 DC voltage, slot median (V) |
| `dc_imed1` | site | ×100 | 0 | MPPT 1 DC current, slot median (A) |
| `dc_imed2` | site | ×100 | 0 | MPPT 2 DC current, slot median (A) |
| `dc_offmpp_min` | site | ×100 | −1 (unknown) | minutes every tracker on the inverter was off-MPP at once |
| `shade_dip_s` | site | ×1 | −1 (unknown) | gate: seconds this array dipped while another did not |

**The `slot_rows` view** joins `slot_site` to `slot_property` on the slot and to `sites`
for the `resource_id`, and returns one row per slot per array (with `_total` as an array)
under the legacy names: `period_end_epoch`, `site`, `period_end` (rebuilt as ISO-8601
UTC from the epoch) and every column above divided back to its legacy unit. A `−1`
default is passed through unscaled, so "unknown" reads as `−1.0` at every scale. Every
`SqliteStore` query and every `tools/` reader goes through it (`_source`, `read_source`).

**What changed from `solcast_data`.**
- *Gone*: the `"index"` rowid, `period_start` and `description` (nothing read either),
  and the `UNIQUE(period_end_epoch, site)` constraint, which the two primary keys replace.
- *Stored once per slot*: every property-wide value. The legacy table copied it onto
  every array's row, and the `_total` row's copy wins when they differed.
- *Not written*: empty night slots (1.15.0b3.dev1). A slot is skipped only when the sun
  is down (zenith ≥ 90°) and every measured and forecast value, property-wide and per
  array, is zero (`coordinator.is_empty_night_slot`; the migration copy applies the same
  rule).
- *New, v2 only*: the gate columns. They have no legacy counterpart, so 1.15.0b2 never
  sees them. `tools/downgrade_v2.py` rebuilds only the legacy table and leaves the v2
  tables, gate values included, in place.
- *Precision*: values round to the scale. A migrated row and a dual-written one hold
  the same integer (see above).

#### Slot gate (record-only)

Each daylight slot also records what its recorder samples show, so a later estimator
gate (step 3) can decide which slots measure shading. **Nothing reads these yet.**
Computed in `slot_gate.py` and `vmodel.py`, pure Python, in the executor, from the same
batched recorder query as the DC capture (about 25 ms a slot on an i5, an estimated
0.1–0.2 s on a Raspberry Pi 4). A failure leaves the defaults and never costs the row.

| Column | Table | Meaning |
|---|---|---|
| `sky_dip_s` | property | seconds every array's normalised power dipped at once (cloud) |
| `sky_dip_runs` | property | separate sky-dip episodes of at least `GATE_RUN_MIN_S` |
| `shade_dip_s` | site | seconds this array dipped while another did not (shade) |
| `export_pinned_s` | property | seconds export was at or above the limit's clipping band |
| `vexcess_s` | property | steady seconds every tracker sat `VMODEL_EXCESS` (+5%) above its learned MPP voltage |
| `vratio_p50`, `vratio_p90` | property | median and p90 of V ÷ model (lowest tracker), the evidence behind `vexcess_s` |
| `sample_gap_s` | property | median sample interval of the inputs |
| `gate_flags` | property | `GateFlag` bits below |
| `gen_steps`, `held_steps` | property | generation steps between 30 s windows, and how many net power absorbed (1.16.0b1.dev1; overlapping windows since dev4) |
| `regulated_steps`, `cut_steps` | property | held steps with tracker voltage moving against power; unabsorbed drops with voltage up ≥ 5% that the grid still carries, judged by look-back |

Everything is **time-weighted** on the merged event timeline (a state holds until the
next one), so 10 Hz, 1 Hz and change-only sensors give the same seconds. Power is
divided by each array's clear-sky plane-of-array shape, which removes the sunrise and
sunset ramp, and a dip is judged against the array's own time-weighted p90 outside
export-pinned time. Inputs per array, best first: DC trackers (V × I), DC power sensors
(`dc_split`), its own generation sensor (`direct`, including microinverter groups), an
energy counter differenced over at least 300 s. A counter's last reading is held to the
slot end while the sensor still reports a number (1.15.0b3.dev3). The recorder logs a
counter only when it changes, so export that never ticked because the house used every
watt is a measured 0 kW rather than a missing series, and the minutes after the last tick
count too. An unavailable counter is not held: it is unknown, not flat.

**Export-hold steps** (`step_measures.py`, 1.16.0b1.dev1, record-only). While an export
limit holds (fixed, zero export or a network operator's dynamic limit), the inverter follows
the house: a load step moves generation and leaves net power where it was. Free running, a
generation step is the sky and lands on the grid. So each slot counts generation steps of at
least `STEP_MIN_W` (300 W) between consecutive `STEP_WINDOW_S` (30 s) time-weighted means, and
how many of them net power absorbed (moved by at most `STEP_HELD_FRACTION`, 25%). That needs
only grid power and generation power, so it works on string inverters and microinverters
alike and never needs the limit. With DC voltage, `regulated_steps` keeps the held steps where
every tracker's voltage also moved at least 1% against power: a battery or a solar-surplus EV
charger can hold net power too, but leaves the trackers on their MPP. `cut_steps` counts drops
net power did *not* absorb with every tracker's voltage up at least 5% from at least 1 kW: the
signature of a generation cap or trip. A limiter does the same when a large load (EV, oven) switches
off while export sits at the limit: it cuts generation and walks the trackers up 5–9%. What tells them
apart is the grid. A cap leaves import up by the generation lost, for as long as the cap holds; after a
load drop, export first overshoots the limit, then settles back *to* it, so the grid ends where it
started. Comparing only the windows either side of the step cannot see that: in 1.16.0b1.dev1 all ten
"cuts" on the owner's 8–9 Nov 2026 history were the limiter, and dev2's test that import rose across
the step still booked one (11 Nov, 11:35:30, export settling from 5.23 to 4.76 kW). Since 1.16.0b1.dev3
a cut is judged by look-back: from a reference window ending `STEP_LIMITER_RESPONSE_S` (30 s) before
the window ahead of the step, to the window after it, generation must fall at least 300 W and import
rise by at least `STEP_CUT_ABSORBED` (75%) of that. Codes allow a limiter up to 15 s (AS/NZS 4777.2
soft limit), 5 s (ENA G100) or 30 s (a US power control system); the owner's GEN24 measured 570
overshoots over 8–11 Nov, median 2.9 s, longest 11 s. So even the slowest has not started by the
reference, and one still winding back at the settled window holds export *above* the limit, which only
lowers import. A step within 90 s of a slot's start or 60 s of its end goes unjudged.
Since 1.16.0b1.dev4 the windows either side of a boundary are compared every `STEP_HOP_S` (5 s)
rather than only every 30 s, and of the qualifying boundaries the largest step within any one
window's span is kept. On the fixed grid a step that straddled a boundary split in two, so whether
it counted, and how, depended on where the slot happened to start: over 179 replayed slots whether a
slot held anything changed with the grid's alignment on 31 (8 at 5 s), and the step test's cut was
missed at 3 of 10 alignments (none at 5 s).
The window matters: a regulator settles a few seconds after each step, and on the 6 Nov 2026 Fronius step test (0 kW then 2 kW) 30 s and 60 s windows
gave 47–60% held in the holds against 0% free running, while 5 s windows could not separate
them. Generation comes from the generation-power sensor when configured, else from the
property's DC trackers. Grid power is taken as import-positive, Home Assistant's and the Energy
dashboard's convention; `CONF_GRID_POWER_EXPORT_POSITIVE` flips a sensor that reads the other
way. Only the cut test reads the sign: the held test uses the size of the change.

`GateFlag` (`const.py`; a test pins this table to the enum, and bit positions are part
of the stored format, so never renumber):

| Bit | Name | Set when |
|---|---|---|
| 0 | `DC_TRACKERS` | per-tracker DC voltage and current were present |
| 1 | `AC_ARRAYS` | per-array AC power was used instead (no DC) |
| 2 | `CROSS_REF` | at least two independent arrays saw the same sky, so sky and shade are separable |
| 3 | `COUNTER_SOURCE` | an array's series came from an energy counter (≥ 300 s windows) |
| 4 | `COARSE` | the median sample interval was above `GATE_COARSE_GAP_S` (60 s) |
| 5 | `PARTIAL` | an input was missing for more than `GATE_PARTIAL_FRACTION` (10%) of the slot |
| 6 | `EXPORT_SERIES` | an export series and limit were available, so `export_pinned_s` is valid |
| 7 | `LOW_SUN` | sun elevation below `GATE_LOW_SUN_ELEVATION` (15°): shadow edges look like cloud |
| 8 | `POA_SHAPE` | dips were judged against the array's plane-of-array clear-sky shape |
| 9 | `VMODEL_READY` | the voltage model was trained, so the `v*` columns are valid |
| 10 | `EXPORT_COUNTER` | the export series came from an energy counter, so `export_pinned_s` resolves no finer than 300 s (1.15.0b3.dev5) |
| 11 | `NET_SERIES` | grid power and generation power were both available, so `gen_steps`/`held_steps` are valid (1.16.0b1.dev1) |
| 12 | `GEN_SENSOR` | generation for the step counts came from the generation-power sensor rather than DC V × I (1.16.0b1.dev1) |

The flags say what was **measurable**, never whether to keep the slot. Thresholds are
applied at read time, so they can be retuned against stored data after the recorder's
roughly ten days of raw samples are gone.

**The learned voltage model** replaces the fixed off-MPP rule, which read 0 through two
fully limited hours on a Fronius GEN24 (limiting raised V 7–9% and cut I 23–27%, never
reaching its I < 0.3× test). Per tracker, `V = a + b·T_amb + c·G + d·ln G`, fitted by
least squares on running sums (no samples stored), decayed daily by `VMODEL_FORGET`
(about a 14-day memory) and persisted in HA `Store`. String length, panel type and the
temperature coefficient land in the fitted numbers. It trains only on steady, unshaded,
non-scan samples with export clear of the limit (or, with no export series, within 3σ
of the fit), and judges nothing below `VMODEL_MIN_G` (150 W/m²). Replayed online over
22 Oct–1 Nov 2026 against export-pinned truth: **0 false slot flags**, 15 of 57 pinned
slots caught; the misses are broken-cloud bursts and shallow trims, where little energy
was lost. `dc_offmpp_min` keeps its old rule during the soak, for comparison.

Since 1.16.0b1.dev4 (issue #109) the model runs **per inverter**, on every paired tracker
of it (the sets `dc_offmpp_min` already used), and the property row takes the worst
inverter. Before, the property's trackers were capped at two, so a third string never
reached it; the cap now binds only the two stored `dc_voltage`/`dc_current` column pairs.
The bypass-shading test judges each tracker against **its own** reference, never the other
trackers' raw volts: strings of different lengths sit 20–35% apart, so the 5% raw spread
rejected every sample and the model never trained (guiguan's 10 Nov store: `n = 0`; on
their 19 Oct trace 1.15.0 trains 0 samples in four hours, dev4 1,323). Once ready the
reference is the model's prediction. Before that it is the tracker's median share of the
slot voltage over the last 48 slots (in memory), used once three slots have been seen, so
a fresh model, or one after a restart that is not yet ready, trains from its fourth slot.
**Known limit:** a model that is not yet ready has no excess test, so a curtailment
episode during that window can be trained on when export sits below the limit (a ~0 kW
cap does): 60 of 216 samples in guiguan's 19 Oct event, judged alone.

### Total PV energy balance

```
total_pv = pv_actual
```

`pv_actual` is the inverter's total AC output — it already includes self-consumption, grid export and battery charging, so adding `pv_export` or `battery_charge` would double-count. Both are still stored for diagnostics. `total_pv` drives the dampening ratio (`total_pv / pv_estimate`), clipping detection (`total_pv ≥ capacity × clipping_threshold`) and the tuning RMSE. **Configure `pv_actual` to the inverter generation meter, not a self-consumption-only meter** — the latter produces systematically low factors and poor tuning.

---

## Feature 2 — Rooftop PV Tuning

Recovers panel **tilt** by transposing measured irradiance to the panel plane and fitting it to measured `total_pv`. Follows the approach of [Solcast SDK notebook 3.4](https://solcast.github.io/solcast-api-python-sdk/notebooks/3.4%20Rooftop%20PV%20Tuning/) — comparing measured generation against a *per-orientation* model — but adapted to run **offline**: the notebook re-queries the Solcast API for a fresh physical forecast at each candidate orientation, which we can't do on a Pi, so we transpose stored **Open-Meteo** irradiance (GHI/DNI/DHI) instead.

> **Why not the old cosine-ratio tuner?** The previous implementation had only the single configured-orientation `pv_estimate` and re-scaled it by `cos(incidence)/cos(incidence at the seed)`. That normalisation is identity at the seed, so the RMSE surface was flat and the result simply **echoed the configured orientation back** — seed-degenerate, not a measurement. Transposing real per-orientation irradiance removes that degeneracy.

### Algorithm

1. Fetch up to 2000 recent **clear-sky** records (`pv_actual > 0`), including `ghi`/`dni`/`dhi`. The clear-sky gate is applied **in SQL before the `LIMIT`** (see *Clear-sky selection* below) so the result is the most recent 2000 *clear-sky* rows, not the most recent rows of any weather.
2. Skip rows lacking irradiance (`ghi = 0`). The in-tuning cloud re-filter is **disabled** (threshold `101`) when the SQL Kt gate already ran, so it can't wrongly drop rows when OWM is absent and `clouds` is the `100` sentinel.
3. Exclude clipped records (`total_pv` **and** `pv_estimate` ≥ `capacity × clipping_threshold`).
4. Exclude export-limited records (`max(pv_export, pv_export_max) ≥ export_limit_kw × clipping_threshold`, when set) — see below.
5. For each candidate **tilt** (azimuth held fixed — see below), transpose to plane-of-array irradiance (Hay-Davies anisotropic sky by default, isotropic fallback), fit a single capacity scale by least squares (`s = Σ(poa·obs)/Σ(poa²)` — closed-form, no scipy), and score **MAE** against `total_pv`.
6. Minimise MAE via a coarse-to-fine numpy **1-D grid search** over tilt (`_minimize_tilt`: full 5° sweep, then ±5° at 1°, then ±1° at 0.25°). ~30 evaluations; no seed dependence; ~750 ms on a Pi. Drops scipy (no Pi wheel, issue #85).
7. Run in an executor thread; requires ≥10 qualifying irradiance-bearing records; runs daily.

**Azimuth is held fixed at the configured value, not tuned.** It is non-identifiable from this data: a shift in the irradiance↔power time alignment is mathematically degenerate with a panel rotation (~1° of azimuth per ~3 min of offset), and morning shading biases any azimuth estimate westward regardless of method. Fitting it would do more harm than good, so the tuner recovers tilt only; the result echoes the configured azimuth back (the dampening gate's azimuth delta is then identically 0). Recovering azimuth would need precisely-timestamped 15-min irradiance *and* shading-aware AM/PM weighting — a separate workstream.

Solar position (azimuth/zenith, ±1°) is computed locally in `pv_tuning.py` from declination, equation of time and hour angle — no extra library — and the same function populates the `azimuth`/`zenith` columns at write time.

### Tilt identifiability

Tilt is only *reported* when the fit can actually determine it. Changing tilt is nearly degenerate with changing the fitted capacity scale — rescaling modelled POA at one tilt to best-match another leaves only **~1–2% shape residual** across the plausible range (10° vs 20°: 2.16%; 15° vs 20°: 0.98%; 25° vs 20°: 0.84%), and `run_tuning` refits that scale for every candidate, absorbing nearly the whole effect. Once the residual noise floor is comparable, the argmin is set by noise rather than geometry.

`run_tuning` therefore emits `tilt_identifiable` / `tilt_unidentifiable_reason` / `fit_rel_error` from two checks on values the grid search already has:

- **`railed`** — the best tilt sits on a `_TILT_BOUNDS` bound. Not an interior minimum: the optimiser ran out of range.
- **`fit_too_loose`** — relative fit error (`MAE ÷ mean output`) exceeds `_FIT_REL_ERROR_MAX` (0.15).

Calibrated against synthetic records generated at a known 25° tilt (Hay-Davies, matching the tuner's own model — an isotropic generator biases recovery through model mismatch alone):

| synthetic noise | relative fit error | recovered tilt | verdict |
|---|---|---|---|
| 2% | 0.016 | 25.8° | identifiable |
| 10% | 0.080 | 28.5° | identifiable |
| 20% | 0.159 | 32.0° | rejected |
| 45% | 0.332 | 57.5° | rejected |

Real north-facing winter arrays measure **0.37–0.41**, past the point where even a clean synthetic fit fails. Consumers honour the flag: both tuned-tilt sensors read unavailable (keeping the raw value as an `unidentified_tilt` attribute for diagnosis), and `_orientation_diverged` returns `None`, so the orientation advisory cannot fire on a noise-driven divergence.

**Known limitation.** This detects *not determined*, not *confidently wrong*. A systematic low-sun deficit (shading, incidence-angle losses) biases tilt downward while the fit stays tight — synthetic data with a 40% morning deficit and 2% noise returns 3.5° for a true 25° and passes both checks. Separating that from genuine geometry would require distinguishing shading from orientation, which this fit cannot do; a test pins the gap so it stays visible.


### Clear-sky selection — clearness-index (Kt) gate

Tuning needs sun-angle diversity across seasons; the clear-sky rows are chosen in `async_get_records_for_tuning` by one of **two mutually exclusive gates**, both applied in SQL before the `LIMIT`:

- **Kt gate (preferred, used whenever Open-Meteo irradiance is enabled — the default).** A row qualifies when the **measured clearness index** `Kt = ghi / clearsky_ghi(zenith) ≥ CONF_KT_THRESHOLD` (default `0.75`, configurable 0.5–1.0), judged only where the sun is meaningfully up (`zenith < KT_ZENITH_MAX = 85°`) and the clear-sky reference is non-trivial (`clearsky_ghi(zenith) ≥ KT_GHI_CS_FLOOR = 40 W/m²`). `clearsky_ghi` is the pure-Python Haurwitz model registered as a SQLite function so the gate runs in-query; the comparison is written in multiply form (`ghi ≥ Kt × clearsky_ghi`) to avoid dividing by a near-zero reference.
- **Cloud gate (fallback, only when Open-Meteo is disabled).** The legacy OWM total-cloud gate `clouds < cloud_threshold`.

**Why Kt replaced total cloud.** Total-cloud % over-rejects genuinely clear slots that happen to carry harmless **high/mid cloud** (cirrus, distant cumulus) — those slots have near-full ground irradiance but a non-trivial reported cloud fraction, so a `clouds < 30%` gate discards usable clear-sky data. `Kt` measures the *actual* irradiance reaching the ground relative to a clear-sky reference, so it admits those slots and excludes only real attenuation — independent of any model cloud %. On the real winter DB this widened the clear-sky set roughly 9× (≈2 records under the cloud gate → ≈18 under Kt ≥ 0.75), which is what let the transposition tuner converge where the legacy path returned "insufficient". The Kt gate shipped in **v1.7.0**, built on the Open-Meteo transposition work.

> As of **v1.10.0b1**, dampening's clear-sky **quality weighting** also uses measured Kt when Open-Meteo is enabled (see [Feature 3 → Clear-sky quality weighting](#clear-sky-quality-weighting)), falling back to the cloud bands only when Open-Meteo is off.

### Export limit filtering

A site with a grid export cap produces artificially low `total_pv` while `pv_export` is pegged at the limit, which would pull the optimiser toward a shallower/more-northerly geometry. Records at the ceiling are excluded:

```
is_export_limited = export_limit_kw > 0 AND max(pv_export, pv_export_max) >= export_limit_kw × clipping_threshold
```

Reusing `clipping_threshold` keeps marginal export values; `export_limit_kw = 0` (default) disables it. This filter matters more now: with a capacity scale fitted across all records, a cluster of export-curtailed points would drag the fit. Results surface on the `Tuned Panel Tilt` sensor (`azimuth` — the fixed configured value, `azimuth_tuned: false`, `rmse_kw`, `mae_kw`, `capacity_scale`, `n_records` attributes) and the Configure page. The `battery_full + export_capped` double-curtailment case remains a known AC-side limitation, addressed by the DC-telemetry [roadmap](#curtailment-aware-actualforecast-filtering-dc-telemetry-off-mpp-detection).

**Why the test is on the peak, not the mean (issue #86).** `pv_export` is a half-hour *average* and an export limit binds *instantaneously*. A slot pinned at a 5 kW limit for ten minutes and then clouded over for twenty averages 2.33 kW — 47% of the limit — and slips through a 0.95 gate as uncapped, while its `pv_actual` is depressed by the capped portion. Every curtailment episode has two such shoulder half-hours by construction. `pv_export_max` records the interval peak alongside the mean, so `max ≥ limit` says capping occurred whatever the duty cycle was. It is stored as a **max rather than an at-limit fraction** deliberately: a fraction bakes the limit in force at write time into the row and is wrong the moment a DNSP dynamic or backstop limit changes it, whereas a max stays limit-agnostic and can be re-judged against whatever limit applied.

---

## Feature 3 — Adaptive Shading Dampening

Computes per-hour dampening factors from historical clear-sky actual-vs-estimate ratios. Based on [Solcast SDK notebook 3.4b](https://solcast.github.io/solcast-api-python-sdk/notebooks/3.4b%20Rooftop%20Shading%20Corrections/). Because `pv_actual` is a 30-minute average, within-period cloud transients are already smoothed, making the ratio a stable input.

### The "tuned estimate" prerequisite, and our convergence gate

Notebook 3.4b requires a **tuned** Solcast estimate as input: 3.4 first corrects tilt/azimuth/capacity, then 3.4b computes the *residual* `measured / estimate` ratio. Running shading on an un-tuned estimate makes each factor silently absorb orientation error as well as shading.

This integration follows the same tune→shade shape, but the tuning loop is **advisory**: `compute_dampening` consumes the raw base forecast, and `run_tuning`'s output is surfaced only on the Tuned Panel Tilt/Azimuth sensors — never fed back into the estimate. The user closes the loop by applying the suggested orientation in their **Solcast account**. So our dampening is a **residual-bias** correction that equals "shading" only when the Solcast site is well-configured.

A mis-configured site can bake orientation error into the curve, so `_run_dampening` checks for it: `_orientation_diverged` compares the latest tuning result against the configured seed, and when tuning is nominally confident (`n_records ≥ DAMPENING_GATE_MIN_RECORDS`, 50) **and** tilt or azimuth diverges materially (`|Δtilt| > 15°` or shortest-circle `|Δazimuth| > 25°`), an `orientation_diverged` repair issue is raised. Per-site aware (each site judged against its own seed) and on by default (`CONF_DAMPENING_GATE`, kept as the option key for config compatibility).

The check is **advisory only as of 1.10.0b8** — it warns, it does not suppress. It previously forced that target's factors to a neutral `1.0`. That was the wrong trade, for two reasons. First, the trigger is the tuned tilt, and tilt is frequently *non-identifiable* from this data: rescaling POA at one tilt to best match another leaves only ~1–2% shape residual across the whole plausible range, so the least-squares capacity scale absorbs nearly the entire tilt effect and the argmin is decided by noise (on a real north-facing winter install the estimate carried a 0°–48° bootstrap CI and swung 7.8°–30° across ten days, passing within 0.05° of the 15° threshold). Gating a well-determined measurement on a poorly-determined one inverts the reliability ordering. Second, the harm is asymmetric and silent: a false trigger removes *all* shading correction with no user-visible cause, while a missed one leaves a curve carrying some orientation error — which, since `_push_dampening` clamps to `[0, 1]`, can still only pull an over-forecast down. The legacy `dampening_gated` issue id is deleted on unload so pre-b8 issues do not linger.

### Why cloud filtering is essential

The factor `total_pv / pv_estimate` reflects shading geometry on a clear day but cloud attenuation (already modelled by Solcast) on a cloudy one — including cloudy records corrupts the factor, so a cloud signal is needed to filter them. That signal comes from either source: **Open-Meteo** supplies a keyless `cloud_cover` (default-on), and **OWM** supplies one when configured. When OWM is absent, Open-Meteo's `clouds` doubles as the cloud source, so **OWM is now optional** — a cloud source is required, but not specifically OpenWeatherMap. (Tuning's clear-sky selection has moved off cloud cover entirely onto the measured Kt gate — see [Feature 2](#clear-sky-selection--clearness-index-kt-gate); as of v1.10.0b1 dampening's quality weighting does too — see [below](#clear-sky-quality-weighting) — falling back to the cloud bands only when Open-Meteo is disabled.)

The design is **fail-safe**: when *no* cloud source is available (OWM unconfigured **and** Open-Meteo disabled, or a fetch fails), cloud cover defaults to *unknown* and is coerced at the DB-write boundary to the **`100` sentinel** — a value the clear-sky filter excludes. So such a record can never masquerade as clear sky: tuning finds nothing to fit (returns `None`), dampening reports `no_data` (stays neutral, pushes nothing), and the Cloud Cover / Weather sensors show *unavailable* rather than a misleading `0`. `async_setup` raises an `ISSUE_OWM_REQUIRED` repair issue only when a cloud-driven feature is enabled with **neither** Open-Meteo nor OWM configured; enabling either source clears it on reload.

*Why `100`, not `0`:* both are valid real readings, so the unknown sentinel must sit on the excluded side. `0` collides with real clear sky (would be trusted); `100` collides with real overcast (already excluded — safe). The same reasoning fixed the falsy-`0` bug in v1.6.2/3.

### Clear-sky quality weighting

Each record's quality weight grades how clear its sky was — clearer being the best data for a shading ratio. The basis depends on whether Open-Meteo irradiance is available, exposed per slot as `clear_sky_basis` (`kt` or `cloud`):

**Kt basis (default, Open-Meteo on — v1.10.0b1).** The measured clearness index `Kt = ghi / clearsky_ghi(zenith)` drives the weight, graded down from the configured `CONF_KT_THRESHOLD` (default `0.75`):

| Clearness index Kt | Weight |
|---|---|
| ≥ threshold | 1.0 — clear sky, full quality |
| threshold − 0.15 to threshold | 0.6 — marginal |
| threshold − 0.35 to threshold − 0.15 | 0.3 — poor but usable |
| below threshold − 0.35 | 0.0 — excluded (overcast) |

Records where the clear-sky reference is below `KT_GHI_CS_FLOOR` (40 W/m², near-horizon sun) yield no meaningful Kt and are dropped, matching the tuning gate. This replaces the cloud bands because the model cloud field is biased high and false-overcasts clear days — over-rejecting exactly the clear records a shading ratio needs.

**Cloud basis (fallback, Open-Meteo off).** The legacy three-band total-cloud weight:

| Cloud cover | Weight |
|---|---|
| Below threshold | 1.0 — clear sky, full quality |
| Threshold to 1.5× threshold | 0.6 — marginal |
| 1.5× threshold to max\_include | 0.3 — poor but usable |
| Above max\_include | 0.0 — excluded |

Default cloud threshold 20% (configurable 10–50%); default max\_include 60%. Either basis feeds the same clear-sky clipping detection (a clear-sky slot pinned at the clip ceiling is curtailment, not shading).

### Geometric proximity weighting

Each record is weighted by how close its solar geometry is to the target slot, since shading from nearby objects is highly angle-dependent:

```python
zenith_weight  = exp(-0.5 × (Δzenith  / 10°)²)
azimuth_weight = exp(-0.5 × (Δazimuth / 20°)²)
combined_weight = quality_weight × zenith_weight × azimuth_weight   # quality_weight = Kt- or cloud-based
```

### Seasonal window

A day-of-year window is applied in the DB query across all years: **28 days back, 14 days forward** (`DAMPENING_WINDOW_BACK_DAYS` / `DAMPENING_WINDOW_FORWARD_DAYS`). Early on it gives natural extrapolation from seasonally-similar dates; as the DB grows, same-year matches dominate. The same clipping detection used in tuning excludes clipped records before they contribute (counted in `hour_XX_clipped_excluded`).

**Why it is asymmetric.** The live target day is always *today*, so the forward half of a centred window can only ever be filled from a **previous year** — on a first-year install it is empty, and the window is permanently half-populated. That truncates the quality-weighted record count `x`, and with it α. Measured on the 3 Aug 2026 store, same code and same DB, varying only how much of the window exists: a slot scored α `0.31` as "today" against `0.63` once later data had surrounded it. Reaching further back puts the extra span where data can actually exist. The forward half is retained so a second-year install matches the season on both sides, and to avoid a discontinuity — a window that only widened once a year of history existed would make dampening abruptly shallower on the anniversary.

The day difference is **signed and wrapped onto the year**. The former `ABS(doy(record) − doy(target)) ≤ window` form could not cross the New Year boundary: for a 5 January target it scored 29 December as 355 days away rather than 7, silently excluding the immediately preceding week — the most seasonally relevant data available — for every install through the turn of the year.

### Confidence model (α blending)

The DB factor is blended with a **neutral `1.0` anchor** — the base integration's own factors are never read in:

```
final_factor(h) = (1 − α) × 1.0  +  α × db_factor(h)

α        = x² / (x² + midpoint²)
x        = quality_weighted_count (Σ combined_weight per record)
midpoint = 30 / average_quality
average_quality = Σ(combined_weight) / Σ(geometry_weight)   # geometry-weighted mean quality_weight
```

So with little data the factor sits near a no-op `1.0` and ramps toward the measured ratio as confidence builds. Scaling the midpoint by average quality means a looser cloud threshold needs proportionally more records before the DB factor is trusted.

**`average_quality` measures sky clarity, not geometric spread.** It is the *geometry-weighted* mean of `quality_weight` — the average clearness of the records that actually inform this slot. Dividing `Σ combined_weight` by a plain record count instead (the pre-1.10.3 form) conflated the two: a record hours away in solar position contributes ~0 to the numerator but a full 1 to the denominator, so `average_quality` fell as the history window grew, and via `midpoint = 30 / average_quality` **collecting more history raised the confidence bar**. On a live 67-day store it pinned `average_quality` near `0.2`, inflated the midpoint from 30 to ~140, and capped α at `0.13` — leaving the pushed factors within 2% of neutral while the measured shading ratio sat at `0.38`. Pinned by `test_collecting_more_history_cannot_lower_confidence`.

**`db_factor` is an energy-weighted aggregate, not a mean of ratios.** It is

```
db_factor(h) = Σ(wᵢ · actualᵢ) / Σ(wᵢ · estimateᵢ)
```

and deliberately **not** `Σ(wᵢ · actualᵢ/estimateᵢ) / Σ wᵢ`. Two reasons. First, `E[A/F] ≠ E[A]/E[F]`, and `A/F` has an exploding right tail as `F → 0` — a slot forecast at 0.2 kW that produced 1.0 kW enters a mean at `5.0`. Second, and worse, `_push_dampening` clamps the *blended* factor to `[0, 1]`, so an estimator that can return a mean above 1.0 doesn't merely overshoot — it clamps to "no dampening" and silently discards real shading. Nine records at `0.8` plus one at `4.1` mean `1.13` → clamped → 20% shading lost. The base polls Solcast ~9×/day and a poll can re-issue a clear afternoon as cloudy, so those records are *not* rare, and because the sky genuinely was clear the Kt gate awards them **full quality weight**. Under the aggregate form each record's influence is bounded by its own energy. Capping each ratio at 1.0 was rejected: capping the upside but not the downside is biased and would over-dampen an unshaded array with merely noisy forecasts. A weighted median independently agrees with the aggregate to ~0.01 (issue #52, fixed 1.10.0b7).

**The ratio's denominator must be the base's *undampened* forecast.** The `pv_estimate` exposed by the base's `detailedForecast` has already been multiplied by the factors this integration pushed, so dividing by it measures `R/f` rather than the true ratio `R`. Substituting into the blend above gives a fixed point of

```
f* = [ (1 − α) + √((1 − α)² + 4αR) ] / 2      →   √R   as α → 1
```

which is *stable* for all α < 1 (`|g′(f*)| = αR/f*² < 1`) — so it never oscillates, it quietly settles on the wrong answer and looks converged. A genuinely 50%-shaded slot rests at 0.71 rather than 0.50. The loop's cost is negligible while α is starved (~0.013 at α = 0.23) and reaches ~0.20 at α → 1, i.e. it appears only once the feature matures. Fixed in 1.10.0b6 (issue #50) by storing `pv_estimate_undampened` from the base's `query_forecast_data` action and dividing by that; records lacking it (pre-upgrade — the base keeps only ~28 days of undampened history) fall back to the dampened figure rather than being dropped.

| Quality-weighted records | α (20% thr, avg q 0.9) | α (35% thr, avg q 0.5) |
|---|---|---|
| 0 | 0.00 | 0.00 |
| 10 | 0.10 | 0.04 |
| 30 | 0.50 | 0.20 |
| 60 | 0.80 | 0.50 |
| 100 | 0.92 | 0.74 |

**Early stability clamp:** when α < 0.5 the result is constrained to ±15% of `1.0` (0.85–1.15), so a single anomalous day can't distort the curve while data accumulates. A slot with no usable data stays at `1.0` (`no_data`), so dampening works from day one — a fresh install pushes neutral factors until data builds.

**Convergence guidance by climate** (illustrative for an unconstrained site; see the curtailment caveat in the [roadmap](#curtailment-aware-actualforecast-filtering-dc-telemetry-off-mpp-detection)):

| Climate | Threshold | Expected time to full confidence |
|---|---|---|
| Clear (Perth, inland QLD) | 20% | 4–6 weeks |
| Mixed (Melbourne, Sydney) | 20–25% | 8–12 weeks |
| Overcast (Hobart, coastal) | 30–35% | 6–10 weeks at relaxed threshold |

### Opt-in sun-position estimator (1.14.0b1)

`CONF_SUNPOS_DAMPENING`, off by default, swaps `compute_dampening` for `compute_sunpos_dampening` on every slot the history covers:

```
factor(h) = (Σ wᵢ · actualᵢ + p) / (Σ wᵢ · estimateᵢ + p)

wᵢ = exp(−½ [(Δelev / 3°)² + (Δazim / 12°)²])     all weather, no clear-sky gate
p  = SUNPOS_PRIOR_KW = 0.5                          pseudo-energy toward neutral
```

It exists for a **hard horizon** ([#91](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/91): a single array at 60°N, where output goes from ~0.1 to ~0.9 of forecast across 3–4° of elevation). The standard estimator fails there in two separate ways:

- **The kernel smears the edge.** At σ 10° a record taken 8° above the target still carries weight ~0.7, so records from after the sun clears dilute the ones from behind the obstruction. Replayed on the #91 store, the 08:00 slot's measured ratio was 0.71 against ~0.1 for records actually taken below the edge.
- **The confidence blend holds the factor back.** By mid-October that install's α was 0.3–0.77, and while α < 0.5 the early clamp floors the factor at 0.85.

The ablation in the walk-forward replay shows the second is the larger effect. Removing α at the *standard* kernel width already cuts #91's error by 14%. That is why the 28 Sep kernel-narrowing test, which kept α, found nothing.

Dropping the clear-sky gate is deliberate. One factor is applied to every day, so fitting it to clear days alone measures half the population it will be applied to. On #91, overcast mornings are over-forecast too (~0.45 of forecast against ~0.35 clear, sun below 15°), so the deeper all-weather factor improves them as well. A weather-aware blend gained only ~2% over a single factor, even with the realised beam fraction as an oracle input.

**Coverage fallback.** Below `SUNPOS_MIN_COVERAGE_KW` (2.0) of geometry-weighted forecast, the function returns `None` and the slot keeps the standard estimate. An unseen sun position is unknown, not unshaded. This is the high-latitude winter case: at 60°N history covers the sun's path until about 1 Nov, but by mid-November only 4 of 13 daylight slots are covered, and in December none. Falling back to neutral there would undo the correction exactly when the obstruction blocks the whole day. Clipping exclusion, the undampened denominator and the export-curtailment ceiling are shared with the standard estimator (`_record_estimate`, `_clearness`, `_export_ceiling`).

**Why opt-in.** The replay (each day rebuilt from prior records only, the shipped function with its fallback) against the standard estimator, as summed half-hourly |error|:

| Array | Δ vs standard | 95% CI | Days better |
|---|---|---|---|
| #91 hard horizon (38 d) | −18.5% | [−71.6, −30.1] kWh | 31/38 |
| Soft morning shading (85 d) | −4.8% | [−18.2, −6.4] kWh | 55/85 |
| Unshaded (85 d) | +0.9% | [−1.5, +6.5] kWh | 46/85 |

Without the blend it follows noise that α smooths out on an array with nothing to correct. The constants were fixed from this replay before the code was written. Re-tune them only against a fresh one. Evidence-based shrinkage, which would let the estimator be safe by default, is the open follow-up.

### How the push lands: the base's granular dampening

`set_dampening` is not a simple setter — the base has **two** dampening stores and the call selects which one is live (`dampen.py::get_factor`):

| `entry_options["site_damp"]` | factors used |
|---|---|
| off | traditional `damp00…damp23` from the base's own options |
| on | granular `solcast-dampening.json`: an **`all` key wins outright** over every per-site key; a site *absent* from the file gets a hard `1.0` |

Consequences this integration must respect:

- A per-site push (`site=<resource_id>`) sets `site_damp = True` in the base's options, so **our push enables granular dampening as a side effect** — every push names a site, single-site installs included. The user never ticks the box, and clearing it is undone by the next 6-hourly push (clearing it also *deletes* the file, per `__init__.py`).
- A global push (no `site`, 24 factors) writes `damp00…23` and, *if granular factors exist*, sets `site_damp = False` and permits the reset that deletes the file. The global and per-site pushes are therefore mutually destructive: the global push would tear down the store the per-site factors live in, not merely overwrite them. So `_run_dampening` never makes a global push alongside per-site ones. Without site groups the property-wide curve is sent per site, to every discovered Solcast site; the global hourly push survives only as the fallback when no site has been discovered. The deletion runs in the base's options listener, a separate task, so a global push followed at once by a per-site push can lose the per-site entry if the table was populated. Outside that fallback `damp00…23` are never written. 1.13.0 to 1.14.0b1 reset a single-site upgrade's leftover hourly values to 1.0 on an empty table (`_neutralise_traditional_dampening`), but nothing distinguished that leftover curve from values the user had tuned by hand, so the reset overwrote those silently and was removed. The leftovers are inert while granular dampening is on, which every per-site push re-enables.
- 48 factors with no `site` are assigned to `all` by the base, which then shadows every per-site key silently. We only ever push per-site, so we cannot create one; a pre-existing `all` (manual call, older version) voids the whole per-site scheme with no error. First thing to check when per-site dampening "has no effect".
- The base rejects a file whose sites disagree on factor count, or whose count is not 24/48 — it discards **all** of it and logs. This is only checked when the file is loaded (startup, or an external edit), not on a `set_dampening` call, so a table left half 24/half 48 by a restart mid-push is binned on the next start and rebuilt by our next push. We emit 48, or 24 when the entries we don't manage hold 24.
- Indexing is **local** time-of-day: `_get_granular_factor` uses `period_start.hour` for a 24-list and `hour*2 + (1 if minute else 0)` for a 48-list. This is why `_compute_dampening_slots` builds its slot grid on local time rather than UTC.

**Defences** (`_read_base_granular_factors` / `_granular_conflict` / `_push_factor_count`, checked once per dampening run before the per-site pushes). Factor counts are judged on the entries we **don't** push to: our own are about to be overwritten, and counting them would make the 24-factor entries every install held before the switch to 48 block the first 48 push forever. The table is read from the base's runtime data (`entry.runtime_data.coordinator.solcast.dampening.factors`), not its JSON file — no blocking I/O, no path guessing, and every attribute hop is a defensive `getattr` so a base refactor degrades to "no check" instead of breaking the push. Both conflicts raise the `granular_dampening_conflict` repair issue, which is cleared when the table is healthy:

| conflict | push | why |
|---|---|---|
| `all` key present | **continues** | Our factors are inert while it exists, but writing them is harmless and means they are already correct the instant `all` is removed. Withholding would add a second failure to diagnose. |
| foreign sites hold one consistent count | **continues at that count** | 48 by default; 24 when a site we don't manage holds 24, since adding 48s beside it is precisely what makes the base discard everything and disable dampening for *all* sites. |
| foreign sites disagree on count, or hold one the base rejects | **skipped** | The base will bin the table whatever we add, so pushing cannot help. |

The asymmetry is the point: skip only when pushing is what does the damage.

Separately, the base's own **automatic dampening** makes `set_dampening` raise `ServiceValidationError` outright; `_read_base_auto_dampen()` detects this and skips the push rather than erroring every cycle. Since 1.16.0b2 it also raises the `base_auto_dampening` repair issue (the log warning stays, once per block), cleared on the next unblocked run or on unload. Because turning the base's auto-dampening off empties its granular table, `_dampening_due` runs the dampening on the first update after the block lifts instead of waiting out `DAMPENING_INTERVAL_HOURS`.

**Shadow mode** (`CONF_DAMPENING_SHADOW`, off by default) runs the whole calculation and sends nothing. It is enforced inside `_push_dampening`, the single method every push goes through, rather than at each caller. The checks that only protect a push (the base's automatic dampening, the granular table) are skipped, and their repair issues cleared, so it can run beside the base's own model. It does not reset factors already pushed: nothing distinguishes a leftover curve from values the user wants. The shading ratio divides by the undampened forecast, so another dampening being applied meanwhile does not bias it, except on records where that forecast was unavailable.

### Resolution, schedule and diagnostics

The calculation runs at **48 half-hour slots/day**, each with its own α, and all 48 are pushed — the base's finest grain, matching Solcast's 30-minute periods. Previously adjacent pairs were averaged into 24 hourly values; nothing recorded why, and it halved the contrast at a sharp shading edge that crosses within half an hour (issue #91). Pairs are still averaged (`average_slot_pairs`) for the global fallback and when matching another site's 24-factor entries. The `hour_NN_*` attributes below remain an hourly summary (mean of the two slots), not the wire values; the raw 48-slot curve is in the diagnostics download. Recomputed every 6 hours (or via the `run_dampening_update` service). The `Dampening Hours with DB Data` sensor exposes per-hour diagnostics:

```yaml
hour_14_factor:           0.847      # mean of the hour's two pushed slots
hour_14_alpha:            0.72       # DB confidence (0 = neutral, 1 = pure DB)
hour_14_source:           db_blended # db_history | db_blended | no_data | night
hour_14_quality_records:  31.4       # quality-weighted record count
hour_14_avg_quality:      0.81       # geometry-weighted mean clear-sky weight of contributors
hour_14_clipped_excluded: 2          # shown if > 0
overall_source:           db_blended
```

---

## Feature 4 — Short-range Forecast Correction (Dropped → re-scoped as Feature 7)

> **Status: dropped as a forecast *correction* (v1.3.0); re-scoped as a *decision aid* in v1.10.0b1 — see [Feature 7](#feature-7--short-horizon-forecast-confidence-load-scheduling-aid).** Recorded for the design record.

The idea was to nudge the next 1–6 hours of forecast from the recent `total_pv / pv_estimate` ratio with an exponentially-decaying correction. It was dropped **as a forecast correction** because:

- The near-term deviation signal is cloud-driven and decays within an hour or two, so the nudge approaches a no-op by +3 — exactly where forecast error is largest.
- It would second-guess Solcast's imagery-based near-term product with a cruder single-inverter ratio plus coarse OWM cloud.
- A now-relative, decaying, per-horizon correction can't go through `set_dampening` (indexed by local time-of-day), so it would fork the forecast into separate "corrected" sensors, forcing users to rewire automations.
- The durable, predictable part is already captured by the DB-driven dampening, whose seasonal day-of-year window also covers individual missing slots.

Re-scoping it to a **decision aid that never publishes a rival forecast** (Feature 7) sidesteps these: it targets the +0–90 min window where local persistence skill is *highest*, emits a confidence score rather than a corrected kW number, and is purely advisory (no `set_dampening`, no forked forecast).

---

## Feature 5 — PV sensor input modes (power vs energy counter)

The original design required HA Statistics `mean_linear` sensors, which introduce a **race** — the external averaging window can reset on its own schedule, unsynchronised with the 30-minute poll, so a read can catch a half-reset value — and assume a perfectly-spaced cadence.

`_read_pv_value(entity_id, mode, key, now_epoch)` resolves each sensor in one of two families (`auto` detects from unit + `state_class`):

- **Power** (`power_kw`, `power_w`) — converted to kW and used directly (the classic Statistics path).
- **Energy counter** (`energy_kwh`/`wh`/`mwh`, `total_increasing`) — the interval average is the energy delta over the **actual** elapsed time:

  ```
  avg_kW = (counter_now − counter_prev) / ((epoch_now − epoch_prev) / 3600)
  ```

  Dividing by real elapsed time (not a hard-coded 1800 s) is robust to polling drift. Returns `0.0` (excluded by the `pv_actual > 0` filters) on the first read with no baseline, a change of entity, a negative delta (reset/rollover), or an elapsed time outside `[0.5×, 2×]` the interval. Baselines `{value, epoch, entity}` persist across restarts via HA `Store`.

  Baselines are keyed by role (`pv_actual`, `group0:ac`, …), so `entity` is what stops a swapped counter booking the difference between two lifetime totals as one slot's output. A baseline without it predates the field and is taken to belong to the current entity.

  A baseline taken inside the current half-hour is **held** until the slot ends, so a mid-slot restart or manual refresh does not shorten the boundary reading. One from an earlier slot is replaced, or the next reading would average over the outage.

**Unfinished slots are not written.** A refresh in the second half of a slot snaps forward to a `period_end` still in the future. `INSERT OR IGNORE` keeps the first row, so `_do_update` skips the insert (and the confidence buffers) until the slot is complete. Live sensors still update.

This keeps `pv_actual` in the same unit as `pv_estimate`, so the tuning/dampening maths is unchanged.

---

## Feature 6 — Multi-site support

Solcast lets a user define multiple rooftop arrays on one property, each at a different orientation. Tuning one tilt/azimuth across them is meaningless, and shading differs per array, so each site is stored, tuned and dampened independently **where the hardware allows**.

**Governing constraint — tuning granularity is capped by measurement granularity:**

| Measurement | Per-array tuning |
|---|---|
| Dedicated AC sensor per array (e.g. Enphase) | ✅ direct |
| Shared inverter AC + per-MPPT DC (e.g. Fronius) | ✅ via DC-ratio apportionment |
| Shared AC, no per-MPPT DC | ❌ not observable |

### DC-ratio apportionment

For a string inverter exposing one AC total plus per-MPPT DC, the AC is split by each string's share of total DC:

```
ac_arrayᵢ = ac_total × (dcᵢ / Σ dc)
```

Since `ac_total ≈ η × Σ dc` (η ≈ constant), this yields each array's production in the AC domain (matching Solcast), sums back to the metered total, and handles clipping proportionally. Guarded against `Σ dc ≈ 0`.

### Per-site forecast — apportionment fallback (v1.10.0b1)

Per-site dampening needs both a per-site *actual* (above) **and** a per-site *forecast* to form a ratio. The companion reads the base's `detailedForecast-<resource_id>` attribute, but many base installs don't populate it, so per-site `pv_estimate` would be `0` and per-site dampening could never engage. `_apportion_total_forecast` fills the gap: it splits the property-wide `detailedForecast` by each site's capacity share,

```
pv_estimateᵢ(slot) = pv_estimate_total(slot) × (capacityᵢ / Σ capacity)
```

applied **only when the configured arrays share orientation** — `_azimuth_spread(azimuths) ≤ APPORTION_AZIMUTH_TOL` (10°, wrap-aware). Capacity-share apportionment of a *half-hourly* forecast assumes the same forecast-per-kW shape across arrays, which holds only at a common azimuth; differently-oriented arrays peak at different times, so a per-slot split would invent phantom timing differences and corrupt the per-site ratio — those are left unapportioned (per-site forecast `0`, the prior behaviour, so no regression). A real per-site `detailedForecast` always takes precedence. This is the prerequisite that makes **per-site shading dampening** (`_run_dampening`'s per-site `set_dampening` loop, already present) actually engage.

### Per-site visibility sensors (v1.10.0b1)

Each configured array gets its **own HA device** (`configured_sites_for_entities()` drives entity setup). The per-site sensors share `SolcastEnhancedSiteEntity`, which attaches a distinct `DeviceInfo` keyed on `entry_id + resource_id` and linked back to the main integration device via `via_device`, so HA groups every entity for one array onto its own card nested under the main device. Because `_attr_has_entity_name` is set, the device carries the array name and each entity name is the bare metric, so HA renders "&lt;Array&gt; Shading" without duplicating the name. Six entities per array:

- **`SiteOutputSensor`** (`<array>` PV Power 30min Average) — the array's measured generation (avg kW over the just-completed half-hour), surfaced from `_site_output` (populated in the per-site write loop); attributes carry the slot `pv_estimate` and `capacity_kw`. `None` until a multi-site cycle has produced a per-site read.
- **`SiteShadingSensor`** (`<array>` Shading) — state is the array's **average daytime dampening factor** (1.0 = no shading, below 1.0 = the measured structural shading applied to that array); attributes carry its discovered orientation (`azimuth_compass`/`tilt`/`capacity_kw`), `shading_pct`, `min_factor`, `hours_with_db`, `clear_sky_basis`, the per-site tuning result, and a **per-site confidence** (each array keeps its own `_site_recent_bias` buffer, mirroring the property-wide advisory). The coordinator retains each array's dampening curve in `_site_dampening_tables` (previously computed-and-pushed but not kept).
- **`SiteTunedTiltSensor`** (`<array>` Tuned Tilt) — the optimised tilt from that array's last PV tuning run (`_site_tuning_results`), with fit RMSE, record count and configured tilt/orientation as attributes. `None` until the array has tuned.
- **`SiteAzimuthSensor`** (`<array>` Azimuth) — the array's orientation as discovered from Solcast. Held fixed and never tuned, so this mirrors the configured value rather than a fitted one.
- **`SiteTuningRmseSensor`** (`<array>` Tuning RMSE, diagnostic) — that array's tuning fit error in kW; the trust signal for its tuned tilt. Tracked per-array because differently-oriented arrays are each fitted against their own records, so the aggregate RMSE blurs them.
- **`SiteCurrentDampeningSensor`** (`<array>` Current Hour Dampening, diagnostic, **disabled by default**) — the factor being applied to that array right now (the current half hour, or the hour if it was pushed hourly). See the property-wide sensor below for the shared semantics.

The entity **display name** comes from an optional per-array field on the `sites` step that defaults to the Solcast site name; precedence is user-entered → Solcast → `Site <short-id>`. The name field uses the embedded-name key convention (the readable key *is* the label), so it needs no translation entries.

### Discovery, config model and storage

`discover_sites(hass)` (shared by coordinator and config flow) enumerates the base RooftopSensors, reading `resource_id`, `name`, `capacity`, `capacity_dc`, `tilt`, `azimuth`, `compass_degrees`. A rooftop is recognised by its **entity-registry platform** (`solcast_solar`), never by its entity id: the base's `RooftopSensor` has never set `has_entity_name`, so the id is `sensor.<site>` on cores before HA 2026.4 and only the device-prefixed `sensor.solcast_pv_forecast_<site>` on later ones, and the registry keeps whichever form the entity was created with. The former `"solcast" in entity_id` filter dropped every pre-2026.4 rooftop, returned zero sites and silently skipped the sites step (discussion #65). The substring test remains only for states with no registry entry (test fixtures). Orientation seeds per-site tuning; `resource_id` keys storage and targets `set_dampening`.

`CONF_SITE_GROUPS` is a list of measurement groups — either a single-site group (`site` + `ac_sensor`) or a DC-apportioned group (a `strings` list of `{site, dc_sensors}`), each optionally carrying an `mppts` list of per-tracker voltage/current capture sensors. `dc_sensors` is a **list**, so one array wired across several MPPTs sums them before its share is taken; the single-entity `dc_sensor` key written by older versions is still read. Note the two DC roles are distinct: `dc_sensors` is **power** (apportionment ratio only); `mppts` is **instantaneous voltage/current** (curtailment capture).

**Topology selector (`CONF_SITE_TOPOLOGY`).** The `sites` step leads with an explicit measurement-topology choice rather than inferring it from the fields, because Solcast data carries no inverter-type signal. `direct` (microinverters / one inverter per array) renders no DC field and `_derive_groups(mode="direct")` makes every mapped array its own single-site group. `dc_split` (one shared inverter, multiple MPPTs) renders the DC field and `_derive_groups(mode="dc_split")` groups arrays sharing an AC sensor into one apportioned group. `shared_no_dc` (one combined meter with no per-array telemetry — a Tesla Powerwall 3, a single revenue meter) renders *only* the selector and derives an empty group list: with one summed reading there is no per-array signal to recover, and apportioning by forecast share would be circular (`actualᵢ/Fᵢ = ΣA/ΣF` for every array, i.e. exactly the property-wide ratio relabelled), so the property is measured as a single aggregate whose hourly dampening curve still separates a morning-facing array from an afternoon-facing one in time. The mode is persisted; for entries saved before this selector existed, `_infer_topology()` derives the default (`strings` present ⇒ `dc_split`, else `direct`). Submissions are validated up front per mode by `_validate_assignments()`: `dc_split` via `_validate_dc_split()` — a missing per-array DC sensor or non-identical AC sensors surface a form error (`dc_split_missing_dc` / `dc_split_ac_mismatch`) instead of the array being silently omitted; `direct` via `_validate_direct()`, which rejects the same entity mapped to two arrays (`direct_ac_duplicate`). That last case is the shared-meter install reaching for the only sensor it has, and it fails destructively when accepted: each array records the whole property, its actual/forecast ratio reads far above 1, and the `[0, 1]` clamp in `_push_dampening` turns that into *no dampening at all* — on a base already flipped into granular per-site mode by the push. For the same reason `default_ac` seeds the generation field only in `dc_split`, never in `direct`. One topology per property (mixed shared/independent installs are out of scope; a hand-authored `CONF_SITE_GROUPS` still supports mixed). A change of mode on submit re-renders the step with the matching fields, preserving entries.

**Field placement by topology (v1.8.0).** Every field lives in exactly one step, decided by topology so nothing is entered twice. Site discovery runs in Step 1 (`_is_single_site`, cached) so the wizard knows the topology before rendering. `_build_site_schema(..., single_site=)` shows the flat per-inverter MPPT V/I fields (`CONF_MPPT*`) on Step 1 **only** for single-array systems; multi-array systems map MPPT trackers per array in the `sites` step instead, and Step 1 hides them. The `sites` step prefills each array's generation field from `CONF_PV_ACTUAL_SENSOR` (`default_ac`, correct for a single inverter feeding several arrays — the shared-meter case) and migrates any pre-existing flat MPPT keys into per-array suggestions (`_seed_flat_mppt`), clearing them on save (`_clear_flat_mppt`). Because multi-array systems no longer carry the flat keys, `MpptDcSensor`'s `max_voltage` spans the property-wide **and** per-site trackers so the diagnostic stays populated.

The `site` column (default `'_total'`) and `(period_end_epoch, site)` key let each site own its rows. Each cycle writes the `_total` row **plus** one per site; `pv_export` is replicated onto site rows (for export-clip exclusion), `battery_charge` stays on `_total`. When no whole-system generation sensor (`CONF_PV_ACTUAL_SENSOR`) is configured — a pure-microinverter install with only per-array sensors — the `_total` `pv_actual` is derived by summing the per-site measured generation, so aggregate tuning/dampening (which query `site='_total'`) are not starved of data; a configured system sensor always takes precedence. Aggregate tuning/dampening pass `site='_total'`; per-site runs pass the `resource_id`. In single-site installs everything is `_total`, so behaviour is identical and per-site logic is inert.

Per-site **tuning** (`_run_site_tuning`) fits each site against its own rows, seeded from its Solcast orientation (azimuth converted to the tuner's frame), surfaced as a `per_site` attribute. Per-site **dampening** is pushed via `set_dampening` with the site's `resource_id`, overriding the base global for that site.

---

## Sensors (18 property-wide)

Names below are the English strings. As of **v1.10.0b10** every sensor names itself with `_attr_translation_key` (no raw `_attr_name` remains), so the displayed name — and, for newly registered entities, the slugified entity id — follows the user's Home Assistant language.

| Name (English) | Unit | Description |
|---|---|---|
| Forecast Now | kW | Current 30-min PV forecast |
| Forecast Today | kWh | Total forecast for today |
| Tuned Panel Tilt | ° | Optimised tilt (`per_site` attribute in multi-site mode) |
| Tuned Panel Azimuth | ° | Optimised azimuth |
| Tuning RMSE | kW | Goodness of fit |
| Tuning Export Limited Excluded | — | Records dropped by the export-limit filter last run |
| Database Records | — | Total DB record count |
| MPPT DC Voltage (max) | V | Diagnostic: latest captured DC telemetry (max string voltage across the property-wide *and* per-site trackers; per-tracker V/I + per-site in attributes). Unavailable when no DC sensors configured |
| Dampening Hours with DB Data | — | Hours with DB-derived factors (per-hour diagnostics in attributes) |
| Current Hour Dampening | — | Diagnostic, **disabled by default**. The factor in effect now: the current half-hour slot, or `mean(slot[2h], slot[2h+1])` for a target that was pushed 24 factors (`period_start` / `period_minutes` say which; the name predates half-hourly pushes and is kept), resolved at read time, so it tracks the wall clock between 6-hourly recomputes. Carries the same `[0, 1]` clamp and rounding as `_push_dampening`, so it matches the wire. Attributes: `raw_factor` (unclamped), `period_start`, `period_minutes`, `alpha`, `source`, `quality_records`, `clear_sky_basis`, `orientation_diverged` (advisory, does not affect the value), `pushed`. A state rather than an attribute so it gets recorder history and can be graphed against measured output; read `alpha` alongside it, since a factor near 1.0 is indistinguishable between "no shading measured" and "not enough records yet" |
| PV Forecast Confidence | 0–100 | Short-horizon load-scheduling decision aid (see [Feature 7](#feature-7--short-horizon-forecast-confidence-load-scheduling-aid)); never pushed to the base |
| Weather Temperature | °C | OWM temperature |
| Cloud Cover | % | OWM cloud cover |
| Battery Charge 30min Average | kW | Configured battery sensor value (restored across restarts) |
| PV Power 30min Average | kW | Period-average generation (restored across restarts) |
| PV Export 30min Average | kW | Period-average export (restored across restarts) |
| Base Integration Status | — | connected / not_detected |

All use `_attr_has_entity_name = True`, `_attr_should_poll = False`, unique IDs `f"{DOMAIN}_{entry_id}_{key}"`, and `DeviceEntryType.SERVICE`. The three 30-min averages extend `RestoringSensorEntity` (HA `RestoreSensor`) so they restore their last value after a restart rather than reading *unknown* until the first half-hour cycle.

---

## Services

| Service | Description |
|---|---|
| `run_pv_tuning` | Force PV tuning immediately (requires DB) |
| `run_dampening_update` | Force dampening recalculation (DB or fallback) |
| `fetch_weather` | Force a refresh of every enabled weather/irradiance source (Open-Meteo, OWM) |

---

## Configuration

No helper sensors are required — map the inverter's sensors directly. The wizard has 5 steps, plus a **Per-site sensor mapping** step shown automatically when more than one Solcast site is detected ([Feature 6](#feature-6--multi-site-support)). The per-step fields are documented in the [README](README.md#configuration); the full key/default reference:

| Key | Default | | Key | Default |
|---|---|---|---|---|
| latitude | -37.9 | | owm\_enabled | False |
| longitude | 145.0 | | owm\_api\_key | "" |
| capacity\_kw | 5.0 | | battery\_enabled | False |
| tilt | 20.0 | | battery\_mode | net |
| azimuth | 0.0 | | battery\_net\_sensor | "" |
| pv\_actual\_sensor | "" | | battery\_charge\_sensor | "" |
| pv\_export\_sensor | "" | | battery\_stat\_sensor | "" |
| battery\_reverse\_sign | False | | auto\_tuning | True |
| grid\_voltage\_sensor | "" | | auto\_dampening | True |
| inverter\_temp\_sensor | "" | | | |
| inverter\_limited\_sensor | "" | | | |
| mppt{1,2}\_{voltage,current}\_sensor | "" | | cloud\_threshold | 20 |
| db\_enabled | True | | cloud\_max\_include | 60 |
| db\_retention\_days | 0 | | clipping\_threshold | 0.95 |
| | | | export\_limit\_kw | 0.0 |

Azimuth uses the Solcast convention (0°=North, positive=West), converted to the internal East-positive frame for tuning (`panel_azimuth_to_internal`). The OWM endpoint is the free Current Weather Data API (`GET /data/2.5/weather`, ~48 calls/day vs the 60/min free limit), parsing `main.temp`, `clouds.all`, `weather[0].description`.

---

## How it was layered

The three features were added in order of increasing risk, each independent and behind its own toggle, so any one can be disabled without affecting the others.

1. **DB storage + OWM weather (foundation).** PV sensor fields in config step 1; a storage toggle and OWM key in options; the coordinator reads sensors and persists. **New dependency: none** (stdlib `sqlite3`).
2. **Adaptive dampening.** `shading_dampening.py`; 6-hourly recalculation; the DB factor blended via the confidence model. Inert when the DB is disabled. **No new dependencies.**
3. **PV tuning (optional).** `pv_tuning.py`; daily tilt/azimuth optimisation behind the `auto_tuning` toggle; lazy numpy import. **New dependency: `numpy>=1.21.0`** (ships with HA; no scipy).

A fourth feature, short-range forecast correction, was designed and dropped, then re-scoped as the Feature 7 decision aid ([Feature 4](#feature-4--short-range-forecast-correction-dropped--re-scoped-as-feature-7)).

---

## Feature 7 — Short-horizon forecast confidence (load-scheduling aid)

> **Status: v1.10.0b1 (MVP — confidence signal).** Re-scopes the dropped [Feature 4](#feature-4--short-range-forecast-correction-dropped--re-scoped-as-feature-7).

A **decision aid** for scheduling deferrable heavy loads (EV, pool pump, hot water): *"can I trust the next few hours enough to turn this on now?"* It is **not** a forecast — it never publishes a rival kW number and never feeds `set_dampening`. The only defensible unique value is the **closed loop**: the base integration is open-loop (Solcast → you), while this companion measures actual production and compares it back, so the advisory annotates trust using ground truth the base never sees.

**Confidence signal (`load_advisory.compute_confidence`).** Each completed daylight slot's `(pv_actual, pv_estimate)` is appended to a bounded in-memory deque (`_recent_bias`). The energy-weighted recent bias over the last `RECENT_BIAS_LOOKBACK_S` (4 h),

```
bias = Σ pv_actual / Σ pv_estimate        (daylight slots, non-zero estimate)
confidence = round(100 · exp(−|ln(bias)| / CONFIDENCE_SCALE))   # 0–100
```

reads ~100 when output tracks the forecast and falls as they diverge (local cloud, shading, or an uncaught bias). `CONFIDENCE_SCALE = 0.45` calibrates the bands: tracking within ~±18% → **high** (≥67), within ~±40% → **medium** (≥34), beyond → **low**. Surfaced on `PvForecastConfidenceSensor` (0–100, `%`) with `rating`, `recent_bias`, `n_slots`, `horizon_hours` and `based_on` attributes. In-memory by design (rebuilds within a couple of daylight hours after a restart); needs collection (DB) enabled.

**Planned next slice — Load Window entities.** A `binary_sensor` "Good Load Window" (the actionable now/not-now trigger) and a timestamp `sensor` "Next Load Window", combining the *base* forecast + battery state + export headroom + this confidence into a recommended window. The hard part is the **battery-aware usable surplus** (PV beyond what the battery and baseload will already consume, not a raw PV total) — its own design step, hence deferred from the MVP. An independent Open-Meteo forward-irradiance "second opinion" (divergence → confidence) is a later upgrade. Full design: `docs/short-horizon-nowcast-spec.md`.

---

## Feature 8 — Geometric shading advisory (sky map)

> **Status: v1.11.0b3 (advisory only).** Read-only. It does **not** feed `set_dampening`,
> and it is deliberately separate from [Feature 3](#feature-3--adaptive-shading-dampening).

Feature 3 measures shading in the wrong coordinates. Shading is a function of **sun
position**, but `shading_dampening` buckets history by clock hour and day-of-year, which
scramble solar elevation, and then applies a clear-sky gate that discards exactly the
overcast records establishing the unshaded baseline. The consequence is structural, not a
tuning problem: on the live reference store the measured morning ratio was 0.30–0.59 while
the pushed factor was 0.97–1.00, and because the push is clamped to `[0, 1]` the error is
entirely one-signed — it can only ever fail to dampen.

This feature reads the same database in sun-position space instead.

### Model

For each record the stored Open-Meteo irradiance is transposed to the panel plane (the same
Hay-Davies sky as PV tuning, via the shared `pv_tuning.cos_incidence` /
`extraterrestrial_normal`), split into beam and diffuse, and the measured-to-forecast ratio
is inverted for the shadow transmission that would explain it:

```
R = k · [ f(elev, azim) · b  +  s · (1 − b) ]

b   beam fraction of plane-of-array irradiance (stored dni / dhi / ghi)
f   shadow transmission — fitted surface, median per 5° × 15° sky cell
k   intrinsic capacity ratio, fitted on high-sun beam-dominated records
s   sky-view factor, fitted on high-sun overcast records
```

`f` is recovered **per record by closed-form inversion**, not by optimisation — no solver, no
scipy, and (unlike PV tuning) no numpy either. `R`'s denominator is `pv_estimate_undampened`,
so the advisory does not measure our own pushed correction back.

### Three ways to get this wrong

All three were hit or nearly hit during implementation, and all three are pinned by tests
verified to fail against the wrong version:

1. **`k` must be fitted separately.** Without it, an array's standing offset against Solcast
   — loss factor, soiling, a mis-stated capacity — is booked as shading.
2. **`s` must be fitted on *high-sun* overcast records only.** Diffuse-dominated records skew
   hard towards low elevation, so pooling every elevation measures the beam shading a second
   time and calls it sky view. Measured on the live store: the pooled fit gives **0.53**
   against a high-sun fit of **0.85** on an unshaded array and **0.77** on its shaded
   neighbour. This bug was live in the first implementation, and the first test fixture could
   not see it either — it had no low-elevation overcast records, so pooling changed nothing.
3. **The headline loss counts the beam term only.** Against a single array the diffuse
   residual conflates a blocked sky dome with Solcast's own overcast bias, and they are not
   separable without a co-oriented reference array. Only the beam mask is attributable to
   shading, so only the beam mask is reported as shading.

### Mechanism classification — what the median DC columns are for

`classify_mechanism` is the **only consumer** of `dc_vmed*` / `dc_imed*`; everywhere else
those columns are write-only. It compares low-sun against high-sun medians per tracker
(current normalised by plane-of-array irradiance first, because current falls at low sun for
the innocent reason that there is less light):

| Voltage ratio | Meaning | `model_valid` |
|---|---|---|
| ≥ `SHADING_UNIFORM_VOLTAGE_MIN` (0.92) | Uniform shadow line across every module — loss is linear in unshaded area | yes |
| ≤ `SHADING_BYPASS_VOLTAGE_MAX` (0.80) | Bypass diodes conducting — a non-linearity no multiplicative factor can represent | **no** |
| between | Undetermined | unknown |

The thresholds are looser than the 0.996 a *differential* measurement gives (`tools/differential_shading_fit.py`), because comparing
one array's low sun against its own high sun carries an innocent Vmp drop (Vmp falls
logarithmically with irradiance and rises as cells cool). Calibrated on a store where the
differential had already proved the shadow uniform: that array reads **0.967** here, so a 0.97
threshold would have misfiled a known-uniform shadow. The **worst** tracker drives the verdict —
one shaded string is enough to invalidate a single factor for the array.

### Why it stays advisory

- The single-array fit is **unreliable below ~15° elevation**. Fitting the same array both
  ways (`tools/differential_shading_fit.py`) agrees to **0.018** above 30° and diverges to
  **0.162** below 15° — worst cell 0.50 — on the 78-day two-array store, with cells inverting
  to negative transmission. The capacity and sky-view terms agree between the two methods to
  within 0.02, so the divergence is specifically the low-sun **beam mask** and not the model
  elsewhere. (An earlier run quoted 0.03/0.39; those figures came from a snapshot whose script
  was never committed, which is why the tool now ships.) The cause is structural: `s` is held constant, but an obstruction
  blocking the beam blocks part of the sky dome too, so `s` is too generous in exactly the
  shaded directions. A worst cell in that band — or any cell driven onto the clamp floor —
  sets `low_sun_uncertain`.
- Shading common to **every** array on the property is absorbed into the forecast residual
  and is invisible here.
- `evaluate()` returns `None` for an unvisited sky cell: unfitted is unknown, not unshaded.

### Surfacing

Fitted every `SHADING_INTERVAL_HOURS` (24 h) in an executor, for the property and each
configured array. `ShadingAdvisorySensor` / `SiteShadingAdvisorySensor` report the
beam-attributable loss as a percentage, diagnostic category, with `worst_bearing`,
`worst_elevation`, `mechanism`, `model_valid`, `sky_view`, `low_sun_uncertain` and
`advisory_only: true` attributes. The **full sky map goes to diagnostics, not entity
attributes** — up to 100 cells would otherwise be written to the recorder on every state
change.

---

## Roadmap

### Database retention (implemented)

`CONF_DB_RETENTION_DAYS` (Storage step; default `0` = keep everything) prunes rows older than the window via `SqliteStore.async_prune` (`DELETE … WHERE period_end_epoch < cutoff`) on a daily timer, independent of auto-tuning. No `VACUUM` — in the steady state SQLite reuses freed pages and the file size stabilises. A value below `DB_RETENTION_MIN_RECOMMENDED_DAYS` (≈13 months) logs a warning (seasonal dampening uses a cross-year window) but is still honoured.

### Indexed day-of-year column for the seasonal dampening scan

The dampening query filters on a *computed* day-of-year expression (`strftime('%j', …)`), which no index can serve — so it is a full table scan that slows on multi-year DBs on SD-card I/O. (The 48× redundant re-scan was already removed.) **Option:** persist and index a UTC day-of-year column at insert time, turning the scan into an indexed range lookup (a schema add + one-time backfill, gated by the existing `PRAGMA user_version` mechanism). **Deferred** — the retention option above already bounds the row count; revisit if per-query cost matters when retention is left at *keep everything*.

### Security hardening (open)

Raised by the 2026-09-04 schema-completeness and security review. None is a defect — the review found **no vulnerabilities** — and each is a judgement call rather than a correction, so they are listed for the next update rather than applied.

The baseline they sit on is deliberately strong and should be protected: `manifest.json` declares `"requirements": []`, so there is **no third-party runtime dependency to inherit a CVE from** (numpy is optional and comes from HA core; storage is stdlib `sqlite3`). Adding a first `requirements` entry is the single change that would create a CVE surface where none exists today.

1. **Pin `aquasecurity/trivy-action@master` to a release SHA.** A mutable third-party ref in a workflow granted `security-events: write`; any push to that action's default branch runs in our CI. Blast radius is bounded (`contents: read`, no repo secrets beyond `GITHUB_TOKEN`), which is why this is hardening rather than urgent. `hacs/action@main` and `home-assistant/actions/hassfest@master` carry the same argument but are materially more defensible, being the HA/HACS ecosystem's own actions.
2. **Narrow `_resolve_base_forecast_entity`'s attribute sweep.** It adopts *any* sensor exposing a `detailedForecast*` attribute as the base forecast source, so anything able to create an entity in HA (a template sensor, another integration, a blueprint) could steer the forecast the dampening push is computed from. Defence-in-depth only — the attacker is already inside the trust boundary. A cheap improvement is to prefer a candidate belonging to the base integration's config entry before falling back to the sweep. **Constraint:** the sweep exists because the base's entity ids are localised (issue #41), so an entry/platform check must be a *preference*, never a filter, or non-English installs regress.
3. **Register the three actions with an explicit (empty) `vol.Schema`.** They take no schema today and ignore `call.data`, so a malformed call is silently accepted and discarded rather than rejected at the boundary. Harmless while they take no input; it stops being harmless the first time one grows a parameter.
4. **Collapse the duplicate validation workflows.** `hassfest.yaml` and `validate.yaml` are fully subsumed by `validate.yml`, which runs both jobs with `actions/checkout@v4` and the `ignore: brands` HACS flag. All runs are green, so this is CI waste (two "Validate" runs plus one "Validate with hassfest" per push), not breakage. `hassfest.yaml` is still on the deprecated `actions/checkout@v3`.

### Promoting the shading advisory into a correction (on hold)

**Where it stands.** The decomposition already exists: `poa_components` splits beam/diffuse/ground, `analyse_shading` fits the capacity ratio `k`, the sky-view factor `s` and the per-cell beam transmission `f`, and `evaluate()` can already return a factor for a given sun position and beam fraction. `evaluate()` has **no callers** — the pieces are staged, not half-wired.

**Why it is not wired.** Three separate blockers, in order of severity:

1. **The single-array fit cannot be trusted near the horizon** (see *Why it stays advisory*), which is exactly where the mask is deepest. Anything pushed must rest on the *differential* fit, which cancels the forecast out of the measurement — that instrument now exists (`tools/differential_shading_fit.py`) but is offline and manual.
2. **The sky-view term is under-sampled.** `s` is fitted on high-sun *overcast* records, of which the 78-day two-array store holds only **23**. That is the term any diffuse correction would carry, and 23 samples will not support it. Winter should supply them; re-run the tool and watch `n_diffuse` before revisiting.
3. **`model_valid` must gate the push.** A multiplicative factor is only defensible while the loss is linear in shaded area. Once bypass diodes conduct, no single factor can represent the array, and `classify_mechanism` already says so — but nothing consumes the flag. Pushing without honouring it would produce confidently wrong corrections on precisely the partially-shaded roofs that most need help.

**Shape of the eventual change**, if all three clear: apply `evaluate()` per site where the map is confident (populated cell, elevation above the uncertain band, `model_valid` true) and fall back to the residual dampener everywhere else. The diffuse component ships with that step, since the decomposition already computes it and merely withholds it from the headline today.

### Curtailment-aware actual/forecast filtering (DC-telemetry off-MPP detection)

**Problem.** When clear-sky output exceeds household load plus the export limit, the inverter *curtails* — `pv_actual` stops measuring available generation, corrupting the actual-vs-forecast comparison on exactly the clear-sky days tuning and dampening depend on. This already affects any site whose export limit sits below its clear-sky peak, and becomes near-universal as two schemes roll out: **variable (dynamic) export limits** set by the DNSP, and **emergency backstop** throttling operated at the market/system level (AEMO/ARENA). They differ only in who sets the constraint and how often it changes; on the DC side they are the same off-MPP excursion, which is why the Tier-1 signal below subsumes both cause-agnostically.

Measured on a 12 k-row Melbourne DB (single 5 kW-export site): ~50% of high-sun clear-sky records (Oct–Apr) are curtailed — clustering in summer, vanishing in deep winter — *inverting* the "clearer = faster convergence" intuition. The raw clear-sky `actual/forecast` ratio reads **0.890**, an apparent 11% shading penalty that is mostly curtailment; two independent corrections both recover **≈0.955**, i.e. ~5% real shading masked by ~6% spurious curtailment.

**Current state (heuristic, AC-side).** Both consumers now handle export curtailment:

| Consumer | Method |
|---|---|
| Tuning (`run_tuning`) | excludes export-limited records (`max(pv_export, pv_export_max) ≥ export_limit × threshold`) |
| Dampening (`compute_dampening`) | clips the forecast to the achievable ceiling so a curtailed record contributes ≈1.0 |

Both read the **interval peak** as well as the mean, so partial-interval capping is caught (issue #86) — but they still infer curtailment from the AC side (output flat, export pegged), so they remain forecast-/limit-dependent, cause-blind, and miss the `battery-full + export-capped` case where no export limit is configured at all ([issue #85](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/85)). DC telemetry removes those limits.

**The off-MPP signal (why DC voltage is ground truth).** Curtailment is a DC-side phenomenon. A PV string is a current source; to deliver less power the inverter walks the operating point off MPP **up the I-V curve toward `Voc`** — voltage rises, current collapses. So an elevated DC string voltage is a *direct measurement* of curtailment, independent of forecast and export limit, and identical regardless of cause. It also unifies the two AC heuristics: inverter clipping and export curtailment are the same off-MPP excursion, so one measured flag subsumes both.

**Tiered detection (graceful degradation).** Because per-string DC telemetry is opt-in and brand-dependent, the best available tier is used:

| Tier | Signal | Catches |
|---|---|---|
| 1 (best) | per-MPPT DC voltage (+ current) → off-MPP | export curtailment **and** inverter clip, cause-agnostic, limit-independent |
| 2 | `max(pv_export, pv_export_max) ≥ export_limit × threshold` (ideally the *dynamic* limit) | export curtailment only |
| 3 | `total_pv ≥ capacity × clipping_threshold` (existing) | inverter AC clip only |

Within Tier 1, each extra DC channel removes a specific failure mode, so more data buys strictly higher accuracy:

- **Voltage alone** — curtailment is definitionally an excursion toward `Voc`; the single most informative channel. Blind spot: a cold clear morning sits at a naturally high `Vmp` *at* MPP → false positive.
- **+ current** — resolves the cold-morning case: curtailment is high-V **and** low-I; genuine MPP is high-V **and** high-I.
- **Per-MPPT (not inverter-aggregate)** — curtailment is enforced at the AC setpoint but distributes *unequally* across strings; only per-string voltage sees which were throttled, at the granularity per-site tuning/dampening already use.
- **+ temperature context** — `Vmp`/`Voc` drift ~−0.3%/°C, so any fixed voltage line is climate-specific. Learning the `Vmp` band from high-current (provably-at-MPP) intervals gives a relative, temperature-tracking threshold needing no user input.

**Consumer wiring (independent of tier).** Tuning **excludes** a flagged record (a flat-topped peak has no geometry to fit — costs ~50% of high-sun clear-sky records at an export-limited site, hence the ~2× slower tuning caveat). Dampening **clips the forecast** to the achievable ceiling (`min(pv_estimate, load + export_limit)`) so the record still contributes ≈1.0 with none discarded — or, with a hard Tier-1 flag, simply neutralises it.

**Storage shape.** Per-record `dc_voltage1/current1/voltage2/current2` (up to `MAX_MPPT_TRACKERS = 2`), kept **per-MPPT** so a later `Vmp`-band calibrator can learn each string; per-site rows carry that site's trackers, `_total` the property-wide ones. Still to add when detection lands: `export_limit` (the active, possibly dynamic, limit) and a derived `curtailed` boolean (`_total.curtailed = OR` across strings). All forward-only. The DC read is **aggregated over the slot** — max voltage (most off-MPP) and min current (most throttled) from recorder history (`_interval_samples` → `get_significant_states`), falling back to the instantaneous state so users can point at raw per-string sensors. The export meter rides the same batched query, reduced to its interval peak (`_interval_peak_kw`); for a cumulative energy counter — the recommended input — that peak comes from `Δenergy/Δt` differenced over a minimum window (`EXPORT_PEAK_WINDOW_S`, 300 s), since the monotonic counter's own maximum is not a power figure and its *per-tick* derivative is quantisation noise: the interval between two adjacent ticks of a stepped counter is reporting jitter, not power (measured on the live store: a 10 Wh tick logged 0.33 s after the previous one read 108 kW). The window bounds the error to `resolution ÷ window` while any capped episode at least that long still registers at the limit.

**Hardware applicability.** The integration consumes HA *entities*, so this works wherever the upstream integration surfaces per-string DC voltage (+ current). **SunSpec Model 160** over Modbus is the common denominator — SMA, Huawei, Sungrow, GoodWe, SolaX, Victron (via GX), Fronius all expose it. Cloud APIs (Growatt/SolarEdge/Solar.web) are unsuitable (latency/rate-limits break per-half-hour sampling). **SolarEdge** is a structural exception: per-panel optimizers hold the string at a fixed DC-bus voltage, so the off-MPP fingerprint never appears — Tier-2 only.

**Rollout.**
1. **Implemented (Phase 1, data-only).** Export-aware **dampening**: `compute_dampening` takes `export_limit_kw` (from the base `site_export_limit` when above 0, else the manual option) and clips the forecast to `total_pv + (export_limit − pv_export)`, floored at delivered output (ratio ≤ 1.0). Curtailed clear-sky records contribute ≈1.0 instead of a penalty, none discarded; a `forecast_clipped` count is surfaced per hour. Validated on the reference DB: high-sun `db_factor` recovers 0.909 → 0.943. Works on the existing database.
   - **Phase 1b (issue #86).** The ceiling now branches on the stored interval peak. Where the peak reached the limit the interval *was* capped, and the mean-headroom ceiling is invalid — not because the arithmetic is wrong (mean headroom is `L − Ē` for any capped fraction) but because headroom is **not fungible across time**: the surplus the forecast expected would have arrived in the very minutes the inverter was pinned. The ceiling is then the delivered output itself. Clipping proportionally instead would need an at-limit duty cycle per row, which is exactly the limit-dependent quantity the max was chosen to avoid; the conservative ceiling needs no such assumption and errs toward under-dampening, the safe direction. On synthetic data (unshaded 8 kW array, 5 kW limit, `tools/simulate_curtailment.py`) a partly capped hour's pushed factor moves from as low as 0.73 to a correct 1.00. An `export_capped` count is surfaced per hour.
2. **Implemented (Phase 2, capture).** Paired per-MPPT telemetry banked each cycle: schema columns (additive `ALTER TABLE`, legacy rows → 0), flat config keys on the site step + per-site fields in the multi-site step (derived into an `mppts` list), and a batched `get_significant_states` read taking max-voltage/min-current over the slot. **Confirmed logging real production data** — a full clear day yields a clean `Vmp` band with `Voc` at first light. Capture only; nothing acts on it yet.

**Still to do** before promotion (waiting on accumulated telemetry): the per-string `Vmp`-band calibrator, the `curtailed` flag + `export_limit` column, and wiring detection into the consumers. *Wing-reconstruction* (fit the clear-sky curve to a day's unclipped points and interpolate the clipped midday to recover curtailed days for tuning) remains proposed — Tier-1 perfects the flag, but recovering generation from an off-MPP point still needs the curve fit.

---

## Dependency handling

Storage has no optional dependency (stdlib `sqlite3`). PV tuning needs only **numpy** (a core HA dependency with Raspberry Pi wheels), imported lazily so an unusual env without it degrades gracefully:

```python
try:
    import numpy as np
    TUNING_AVAILABLE = True
except ImportError:
    TUNING_AVAILABLE = False
    _LOGGER.info("numpy not installed — PV tuning disabled")
```

There is deliberately **no scipy** — it has no ARM/Pi wheel and its from-source build fails under HA (issue #85), so the optimiser is a pure numpy grid search. `manifest.json` keeps `"requirements": []` (numpy is already provided; pinning scipy is what broke the base on Pi).

`manifest.json` lists `"dependencies": ["solcast_solar"]`, so HA refuses setup when the base is absent, and `"single_config_entry": true` — one base, one property, one shared database, so a second add is rejected.

---

## Coordination with the base integration

As a companion, this integration reaches into the base at points that are currently internal. Two open asks to the base maintainer (BJReplay) would make that coupling sturdier:

1. **A supported read interface for forecast data.** The companion reads the per-site `detailedForecast-<resource_id>` sensor attribute (with sensor-state fallbacks), and a legacy `hass.data["solcast_solar"].data` dict when one exists. These are internal and do shift between base releases: 4.6.0 removed `hass.data[DOMAIN]` outright in favour of `entry.runtime_data`, which is what made the Base Integration Status sensor report `not_detected` on healthy 4.6 installs (issue #64). A documented, stable read surface for the forecast, per-site detail, and mere *presence* would let a companion depend on it safely.
2. **`set_dampening` while the base's automatic dampening is on.** The base rejects manual `set_dampening` while its own auto-dampening is enabled, so the companion detects this, skips the push and raises a repair issue (since 1.16.0b2) — users have to turn the base feature off to benefit. A trusted-source / manual-override path would let a companion supply factors without the user disabling the base feature.

A separate enhancement (within this integration, no base change needed): the clear-sky cloud signal currently requires a direct OWM key, but could instead be read from an existing HA `weather.*` entity (met.no, openweathermap) to spare users a second account. Tracked as possible future work.

*Settled during development, so no longer open: pv_actual/pv_power naming (kept `pv_actual` with `pv_power` UI labels), the Statistics-sensor prerequisite (replaced by energy counters), EntitySelector compatibility (lazy import + `TextSelector` fallback), the coordinator design (a standalone companion coordinator with its own update loop, reading base data each cycle), and storage packaging (one integration, not a separate DB add-on).*

---

## Change log

The per-release history lives in [CHANGELOG.md](CHANGELOG.md). This document tracks the design and is aligned to **v1.16.1**, a patch that leaves an unfinished half-hour unwritten, holds the energy-counter baseline until its slot ends, and starts a new baseline when an input is pointed at another counter (see Feature 5). It otherwise carries **v1.16.0**, which promotes `1.16.0b3` unchanged. **v1.16.0b3** is a beta with one change: the main device is registered by passing its fields one by one rather than by unpacking a `DeviceInfo`, which Home Assistant 2026.12 made a dataclass and deprecated unpacking (it stops working in 2027.12), with no design impact. It otherwise carries **v1.16.0b2**, a beta with two changes: it reads the base's `site_export_limit` of 0 (its default until set) as unset, so the manual export limit applies (Feature 2's export-limit source), and it raises the `base_auto_dampening` repair issue while the base's automatic dampening blocks the push, pushing on the first update after the block lifts. It otherwise carries **v1.16.0b1**, a beta that adds record-only export-hold step counts from optional grid and generation power inputs (see *Export-hold steps* under the slot gate), pre-fills a first-time setup from the Energy dashboard and Fronius DC sensors, stops a failed Open-Meteo request from storing the previous weather and fills the half-hours an outage missed, moves the per-slot sample work off the event loop, and fixes the voltage model for three or more trackers and unequal strings (issue #109). It otherwise carries **v1.15.0**, which promotes `1.15.0b3` with one fix (a compacted store that 1.14.0 had given back a legacy table now gains that table's missing columns at start-up, so recording resumes; see *Schema v2 and the slot gate*). **v1.15.0b3** is a beta that moves the store to the normalised schema v2 (about a quarter of the size, migrated automatically with a backup and a verified copy, both formats dual-written until the user runs `compact_database`; see *Schema v2 and the slot gate* under Storage), stops writing empty night slots, opens a database from a newer release read-only, and adds the record-only slot-gate measures and learned voltage model. It otherwise carries **v1.15.0b2**, a beta that adds record-only inverter-side curtailment capture (grid voltage, inverter temperature, an inverter-limited share, the export limit in force and same-sample off-MPP minutes; see *Inverter-side curtailment capture* under Storage, issue #109) and otherwise carries **v1.15.0b1**: a beta that tidies the Battery Storage step (one place for battery input, help text, filtered pickers, W→kW, a reverse-sign toggle, and the sign applied before the clamp; discussion #104) and adds internal typed data models (`models.py`). **v1.14.0** promotes `1.14.0b2` unchanged. **v1.14.0b2** is a beta that stops resetting the base's hourly `damp00…23` options (the hand-tuned values they may hold are never written outside the no-site fallback; see Resolution, schedule and diagnostics) and otherwise carries **v1.14.0b1** unchanged: a beta adding the opt-in sun-position dampening estimator (see Feature 3, *Opt-in sun-position estimator*) for arrays behind a hard horizon (issue #91); it is off by default and the standard estimator is unchanged. **v1.13.1** is a patch that tests the integration against Home Assistant 2026.10.0 with no design impact: 2026.10 types config-flow form schemas as `probatio.Schema`, so each `data_schema=` carries a type-checker annotation. **v1.13.0** promotes `1.13.0b1` to stable unchanged. The 1.13.0 line pushes all 48 half-hour dampening slots instead of 24 hourly means, and always addresses the push to a named Solcast site (single-site included), with the base's global hourly values kept only as a no-site fallback (see Resolution, schedule and diagnostics). **v1.12.0** raised the minimum Home Assistant to 2026.8.0 and brings the integration's HA API use current (`via_device_id` device links, no update listener alongside the flows' own reloads) with no design impact on tuning, dampening or storage. **v1.11.1**, a patch on the stable 1.11.0 line: site discovery now identifies the base's rooftop sensors by entity-registry platform rather than by entity-id substring, so installs whose base predates HA 2026.4 (unprefixed `sensor.<site>` ids) reach the sites step (discussion #65). **v1.11.0** promotes the seven-beta line to stable unchanged. The 1.11.0 line added the geometric shading advisory (Feature 8, b3), the `shared_no_dc` measurement topology for properties with one combined meter and no per-array telemetry (b4), committed the differential shading fit as `tools/differential_shading_fit.py` (b5), and moved both export-curtailment gates onto the stored interval **peak** export `pv_export_max` (issue #86, b7 — see Feature 2). Earlier, **v1.10.0b1** moved dampening's clear-sky quality weighting onto the measured Kt index. Earlier milestones: config-flow field placement by topology + the multi-site MPPT-diagnostic fix (v1.8.0), the move to stdlib `sqlite3` storage (v1.5.0), the scipy→numpy grid-search switch and convergence gate (v1.6.4), the azimuth-convention fix (v1.6.5), clear-sky SQL filtering and `[0,1]` dampening clamp (v1.6.6), the curtailment-aware rollout (Phase 1 dampening clip-forecast v1.6.7, Phase 2 DC capture v1.6.8), DC-telemetry capture + diagnostic sensor (v1.6.9), and Open-Meteo plane-of-array transposition tilt tuning + the clearness-index Kt clear-sky gate (v1.7.0). **v1.10.0b10** is housekeeping against the HA [Integration Quality Scale](https://developers.home-assistant.io/docs/core/integration-quality-scale/checklist) with no design impact on tuning/dampening/storage: actions register in `async_setup` (`action-setup`), the coordinator moved to `entry.runtime_data` (`runtime-data`), the config flow connection-tests an enabled OWM key (`test-before-configure`), and all 23 sensors name themselves via translation keys (`entity-translations`). **v1.10.0** promotes that ten-beta line to stable unchanged; the design content above is current for it.

---

*End of design document*
