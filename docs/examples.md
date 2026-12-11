# Examples

← [Back to the README](../README.md) · [All guides](README.md)

> The entity IDs below are the **English** defaults. On a non-English install Home Assistant builds them from the translated names, so check yours under **Developer tools → States** before copying anything.

## Run a heavy load when the forecast is being trusted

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

## Re-tune after you change something physical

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

## See what dampening is actually being applied right now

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

## Get told when the tuned orientation disagrees with Solcast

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

## Turn on debug logging

```yaml
logger:
  default: warning
  logs:
    custom_components.solcast_solar_enhanced: debug
```
