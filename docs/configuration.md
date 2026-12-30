# Configuration reference

← [Back to the README](../README.md) · [All guides](README.md)

Every page of the setup wizard, field by field. Open it from **Settings → Devices & Services → Add Integration → Solcast Solar Enhanced**; the same pages come back under the integration's **Configure** and **Reconfigure**. The wizard has 5 steps, and a 6th, **Per-site sensor mapping**, appears only when more than one Solcast site is detected.

## Step 1 — Site & System

> **Pre-filled for you on first setup.** If your Energy dashboard already lists your solar production and
> grid export, those counters are filled in here. A Fronius inverter's MPPT sensors are filled in too.
> Peak/off-peak or daily utility meters are traced back to the sensor they meter, or left blank if they
> can't be. Check each pre-filled field and change it if it's wrong. Reconfigure never pre-fills.

<p align="center">
  <a href="../images/config-step1-site.png"><img width="420" alt="Step 1 — Site & System" src="../images/config-step1-site.png"></a>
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

## Step 2 — Storage

<p align="center">
  <a href="../images/config-step2-storage.png"><img width="420" alt="Step 2 — Storage" src="../images/config-step2-storage.png"></a>
</p>

| Field | Default | Description |
|---|---|---|
| Enable history storage | On | Toggle the built-in store on/off |
| Keep history for (days) | 0 | `0` keeps everything. A positive value prunes older rows daily to save space. Seasonal dampening works best with ≥ ~400 days |

The store lives at `config/solcast_solar_enhanced.db`. To browse it, point the [sqlite-web add-on](https://github.com/hassio-addons/addon-sqlite-web) at that path.

**Reading the store yourself.** Query the `slot_rows` view, not the tables under it. Since 1.15.0 the `slot_property` and `slot_site` tables keep every value as a scaled integer, and the view divides each one back to its normal unit. For example, a `dc_offmpp_min` of `1752` in `slot_site` is 17.52 minutes, and `slot_rows` returns it as `17.52`. `-1` means unknown in both. Each column's scale is in the [design document's column reference](../DESIGN_DOCUMENT.md#column-reference). Until you run `compact_database`, an upgraded store also keeps the old `solcast_data` table, which is already in normal units.

## Step 3 — Weather & Irradiance

<p align="center">
  <a href="../images/config-step3-weather.png"><img width="420" alt="Step 3 — Weather & Irradiance" src="../images/config-step3-weather.png"></a>
</p>

Open-Meteo (keyless) is on by default and powers tuning & dampening (see [Prerequisites §4](../README.md#4-weather--irradiance-open-meteo--keyless-on-by-default)). OpenWeatherMap is an optional legacy alternative for cloud/temperature.

| Field | Default | Description |
|---|---|---|
| Enable Open-Meteo | **On** | Keyless irradiance (GHI/DNI/DHI) + cloud/temperature |
| Enable OWM | **Off** | Optional legacy cloud/temperature source; needs a key |
| OWM API key | — | Free key from openweathermap.org (only if OWM enabled) |

If you enable OWM, the key is tested against the API before the step is accepted — a rejected key, an unreachable service or a blank key each fail here with a message rather than being stored and failing quietly on every later fetch. Note that a newly created OpenWeatherMap key can take a couple of hours to activate, so a brand-new key may legitimately be rejected at first.

## Step 4 — Battery Storage

<p align="center">
  <a href="../images/config-step4-battery.png"><img width="420" alt="Step 4 — Battery Storage" src="../images/config-step4-battery.png"></a>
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

## Step 5 — PV Tuning & Dampening

<p align="center">
  <a href="../images/config-step5-tuning.png"><img width="420" alt="Step 5 — PV Tuning & Dampening" src="../images/config-step5-tuning.png"></a>
</p>

| Field | Default | Description |
|---|---|---|
| Auto PV tuning | On | Run tilt optimisation daily (azimuth is held at your configured value) |
| Auto dampening | On | Recalculate and push dampening every 6 hours. This takes over Solcast PV Forecast's dampening: see [granular dampening](troubleshooting.md#about-the-base-integrations-granular-dampening-setting) |
| Shadow mode (calculate, don't push) | Off | Calculate dampening and update the sensors as usual, but send nothing to Solcast PV Forecast. For comparing with another correction. Needs Auto dampening on. Factors already sent stay in use until [you clear them](../README.md#solcast-pv-forecasts-own-automatic-dampening) |
| Warn when tuning disagrees with Solcast orientation | On | Raise a repair issue when the tuned tilt differs from the Solcast tilt by more than 15°. Advisory only: dampening is applied either way. See [the example](examples.md#get-told-when-the-tuned-orientation-disagrees-with-solcast) for when it can fire |
| Sun-position dampening (sharp horizon, beta) | Off | Build each half-hour's factor from records taken with the sun in nearly the same place, in all weather. For an array behind a sharp obstruction such as a building or tree line. Leave off for an unshaded or softly shaded array, where it is slightly worse than the standard estimator |
| Cloud threshold % | 20 | OWM-cloud clear-sky gate: records below this count as clear-sky (used only when Open-Meteo is off) |
| Max cloud % to include | 60 | Dampening ignores records above this (used only when Open-Meteo is off) |
| Clearness index threshold | 0.75 | Clear-sky gate when Open-Meteo is on (the default): a half-hour counts as clear when `Kt = GHI ÷ clear-sky GHI` is at or above this. More reliable than total cloud %, which over-rejects clear slots with harmless high/mid cloud |
| Clipping threshold | 0.95 | Fraction of capacity at which clipping is assumed |
| Grid export limit (kW) | 0 | Tuning excludes records capped at this limit, and dampening scores them neutral rather than as shading; 0 = disabled. A limit above 0 in the base integration is read automatically and takes precedence; the base's default of 0 counts as not set, so the value here applies. Detection uses the **peak** export within each half hour, not its average, so a slot that was capped for only part of the interval is still recognised — this needs your export sensor to be kept in the recorder (it is, unless you have excluded it) |

## Step 6 — Per-site sensor mapping (multi-site only)

<a href="../images/config-step6-sites.png"><img align="right" width="340" alt="Step 6 — Per-site sensor mapping" src="../images/config-step6-sites.png"></a>

Shown when more than one Solcast site is detected. Sites are auto-discovered from the base integration (orientation and capacity come from Solcast). For each site you map its generation sensor, and optionally its per-string DC sensors.

This page appears only for multi-array systems — a single-array system relies on the system-wide sensors from Step 1 and never sees it. It opens by asking **how your arrays are measured**, then shows only the fields that topology needs:

- **Each array has its own generation sensor** (microinverters, e.g. Enphase, or one inverter per array): map each array's own AC/generation sensor; there's no DC field. Each array's field starts **empty** — the same sensor on two arrays would record the whole property's output on each, so that is flagged with an error rather than accepted.
- **One shared inverter, split by DC** (a single multi-string inverter, e.g. Fronius, Sigenergy): put the *same* whole-system AC sensor on every array and give each its **DC/MPPT sensor(s)**, so the shared AC is split between arrays by DC share. Here the AC field *is* pre-filled with Step 1's system-wide PV Generation sensor, since every row carries that same entity. The DC field takes **more than one entity per array** — if an array is wired across several MPPTs (say 4 MPPTs grouped into 2 Solcast sites), select all of that array's trackers and they are summed before the share is taken. Only the ratio is used, so this is exact rather than an approximation. Leaving an array with no DC sensor, or using different AC sensors, is flagged with an error rather than silently dropped.
- **One combined meter, no per-array data** (e.g. a **Tesla Powerwall 3**, or any single revenue meter): choose this when one sensor reports the whole system and no per-string DC is exposed. Nothing is mapped, the step needs no other input, and the property is tracked as one system. This is not a limitation of the integration but of the measurement: per-array output cannot be recovered from a single summed reading, and splitting it by forecast share would only re-label the property-wide figure. You still get full adaptive dampening — the curve is **per half hour**, so an east array dominating the morning and a west one dominating the afternoon are captured naturally; what you don't get are the per-array sensors and per-array tuning.
- The per-site **MPPT voltage/current** fields are the per-array home for MPPT trackers (diagnostics). For multi-array systems they live *here only* — Step 1 hides its MPPT fields. If you're upgrading from an older version that had MPPT entities on Step 1, they're suggested on the first two arrays here for you to confirm (and cleared from Step 1 on save).

See [Multi-site](#multi-site) for how shared inverters are split between arrays.

> **Heads up:** the base integration's own **automatic dampening** must be **disabled** (Solcast PV Forecast → Configure). While it's on, the base rejects manual dampening, so this integration can't apply its factors. It detects this, skips the push and raises a repair issue: see [Solcast PV Forecast's own automatic dampening](../README.md#solcast-pv-forecasts-own-automatic-dampening).

<br clear="all">

## Multi-site

When the base integration has more than one rooftop array, each is stored, tuned and dampened separately (keyed by its Solcast `resource_id`) alongside the property-wide aggregate. Single-site behaviour is unchanged.

The per-site step asks which of these three topologies you have, then shows only the matching fields:

- **Dedicated AC per array (simplest).** If every array is independently metered — microinverters (e.g. Enphase) or one string inverter per array — map each site's own AC/generation sensor. There's no DC field in this mode; each site reports its own AC directly, no apportionment needed.
- **Shared inverter AC.** If several arrays share one AC sensor (a single multi-string inverter, e.g. Fronius), put that same AC sensor on every array and give each its per-string DC sensor; the integration splits the measured AC between them by each array's share of the DC reading (`ac × dcᵢ / Σ dc`), so each array can still be tuned individually. Every array in this mode needs a DC sensor and they must share one AC sensor — otherwise the wizard shows an error rather than silently dropping an array.
- **One combined meter, no per-array data.** If a single sensor reports the whole system and nothing per array is exposed (a Tesla Powerwall 3, say), nothing is mapped and the property is tracked as one system. There are no per-array sensors or per-array tuning, because per-array output can't be recovered from one summed reading.
