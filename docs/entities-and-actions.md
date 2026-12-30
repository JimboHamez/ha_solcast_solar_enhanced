# Entities and actions

← [Back to the README](../README.md) · [All guides](README.md)

Every sensor this integration creates, the actions it registers, and what an *unavailable* or *unknown* state means.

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
| Dampening Hours with DB Data | — | How many of the 48 half-hour slots have factors backed by stored history (per-hour `hour_NN_factor`, `hour_NN_alpha`, `hour_NN_quality_records` and similar, plus `estimator`, `shadow_mode` and `orientation_diverged`, in attributes). The name predates half-hourly factors |
| Current Hour Dampening | — | *Diagnostic, disabled by default.* The dampening factor in effect right now (1.0 = none) — for the current half hour, or the current hour if the base was given hourly factors (`period_start` / `period_minutes` say which) — with `raw_factor`, `alpha`, `source`, `orientation_diverged`, `pushed` and `shadow_mode` in attributes. In shadow mode it is the factor that would apply. A sensor state rather than an attribute, so it graphs over the day |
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

## Services

| Service | Description |
|---|---|
| `solcast_solar_enhanced.run_pv_tuning` | Force immediate PV tuning |
| `solcast_solar_enhanced.run_dampening_update` | Force immediate dampening recalculation and push |
| `solcast_solar_enhanced.fetch_weather` | Force an immediate refresh of every enabled weather/irradiance source (Open-Meteo, OWM) |
| `solcast_solar_enhanced.compact_database` | Drop the old-format history table and reclaim its space, about three quarters of the file. Refuses until the last seven days agree in both formats |

All four take no parameters and act on the configured entry. They stay registered even while the integration is unloaded, so automations that reference them keep validating; calling one in that state raises an error telling you the integration isn't loaded, rather than doing nothing.

They also raise when the work itself fails, rather than logging quietly and reporting success — so an automation step built on one will stop instead of carrying on as though it had run. `fetch_weather` additionally refuses when no weather source is enabled at all, since there would be nothing to fetch.

## Where entities read *unavailable* vs *unknown*

The two are not interchangeable, and the distinction is deliberate:

- **Unavailable** means there is no source to read. *Weather Temperature* and *Cloud Cover* go unavailable when no weather source is enabled or a fetch came back empty; *MPPT DC Voltage (max)* goes unavailable when no per-string DC sensors are configured.
- **Unknown** means the source is fine but the value hasn't been measured yet — a per-array sensor before the first half-hour cycle completes, or a **Tuned Tilt** whose fit couldn't pin the tilt down. Tuned Tilt is deliberately *not* marked unavailable in that case: Home Assistant hides the attributes of an unavailable entity, and those attributes carry the reason and the tilt the fit produced.
