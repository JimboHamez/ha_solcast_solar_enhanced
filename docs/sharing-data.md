# Sharing data in an issue

← [Back to the README](../README.md) · [All guides](README.md)

Real measurements are often the only way to check a problem, especially on hardware the maintainer doesn't have. This page covers what to send, what each file gives away about you, how to take that out, and [a template for the issue](#issue-template).

**Anything attached to a GitHub issue is public,** and deleting it later doesn't recall the copies. Clean the files first, then attach them. If you can't clean something, or aren't sure, say so in the issue instead of attaching it.

## What each file gives away

| File | What it's for | What it reveals |
|---|---|---|
| **Diagnostics download** (`.json`) | Your settings, the latest readings, the dampening curve and the tuning fit | Your coordinates and OpenWeatherMap key are already removed. Still in it: your time zone, your array names, Solcast resource IDs, entity IDs (some inverters put a serial number in them) and the list of your other custom integrations |
| **History export** (`.csv`) | Second-by-second detail around one event | Entity IDs, and how your home uses power. House load and grid power can show when someone is home, so send only the hours that matter |
| **Database extract** (`.csv`, [see below](#a-database-extract-without-your-location)) | Half-hour records over days or weeks | Your generation and export. The sun-position columns are left out, but sunrise times and irradiance still point to your region |
| **Whole database** (`.db`) | Replaying dampening or tuning over your full history | **Your home's location.** The sun-position columns can be worked back to within a few hundred metres, and to a few metres if it still holds the old-format table (upgraded from 1.14.0 or earlier and never compacted). Don't attach it to a public issue |

## Clean the files

Work on copies, in a plain text editor. Replace each name with the same stand-in everywhere, in every file, so the files still match each other.

| Find | Replace with |
|---|---|
| Solcast resource IDs (four groups, like `ab12-cd34-ef56-7890`) | `site-1`, `site-2` |
| Array names, if they identify you or your address | `Array 1`, `Array 2` |
| Serial numbers, names or places inside entity IDs | `inverter`, `battery`, `meter` |
| `timezone`, near the top of the diagnostics file | A UTC offset, such as `UTC+1` |
| The `custom_components` list in the diagnostics file | Delete it if you'd rather not share it, but keep the `solcast_solar` and `solcast_solar_enhanced` versions |

**Leave these alone:** times, numbers, units, and `unknown` or `unavailable` states. Don't fill gaps, round values or turn `unavailable` into `0`: whether a reading was missing or really zero is often the answer.

Then search each file once more for your name, street, town, email address, latitude, longitude and any serial number. Crop or blur screenshots the same way.

## Get the files

### Diagnostics

On the integration page choose **⋮ → Download diagnostics**.

### A history export of one event

1. Open **History**, pick the entities, and set the period to the event plus an hour either side.
2. Choose **⋮ → Download data**.

Do this soon after the event. Home Assistant keeps detailed history for 10 days by default, and only hourly values after that.

### A database extract without your location

Run this in the [SQLite Web add-on](https://github.com/hassio-addons/addon-sqlite-web) on `solcast_solar_enhanced.db`, with your own dates, and export the result as CSV. It needs 1.16.0 or later. It only reads the database, leaves out the sun-position columns, and replaces your Solcast resource IDs with `array 1`, `array 2`. Dates are in UTC, and the end date isn't included.

```sql
SELECT
  period_end,
  CASE WHEN site = '_total' THEN 'total'
       ELSE 'array ' || DENSE_RANK() OVER (PARTITION BY site = '_total' ORDER BY site) END AS array,
  pv_actual, pv_estimate, pv_estimate_undampened,
  pv_export, pv_export_max, export_limit, battery_charge,
  ghi, dni, dhi,
  grid_v_max, inverter_temp_max, inverter_limited,
  dc_vmed1, dc_imed1, dc_vmed2, dc_imed2, dc_offmpp_min,
  export_pinned_s, vexcess_s, vratio_p50, vratio_p90,
  gen_steps, held_steps, regulated_steps, cut_steps,
  sample_gap_s, gate_flags
FROM slot_rows
WHERE period_end >= '2026-12-08' AND period_end < '2026-12-10'
ORDER BY period_end, array;
```

`-1` means unknown in `export_limit` and in every column from `inverter_limited` on, except the `dc_vmed` and `dc_imed` pairs. In those pairs, and in `grid_v_max`, `inverter_temp_max` and `pv_estimate_undampened`, `0` means unknown.

### The whole database

Only send this if you're asked for it, and not in a public issue. Say in the issue that you have it. One private way is to put it in a private GitHub repository and invite `JimboHamez` to it. To get a complete copy, follow [Sharing your database](troubleshooting.md#troubleshooting).

## What to send for curtailment

Use this when your inverter held output back and it was counted as shading, or when output was low and you can't tell why ([issue #85](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/85)).

**The minimum:**

1. The diagnostics download.
2. A history export of one curtailed event with these entities, updating at least once a minute:
   - PV generation power
   - Grid power, saying whether positive means import or export
   - Battery power, saying whether positive means charging, and battery state of charge
   - The limit in force, if your inverter reports one, or its status or limited flag
3. The same export for **a cloudy period with a full battery and no curtailment**. It shows whether a test for curtailment would wrongly catch ordinary cloud.
4. What limited the output, and how you know.

**These help a lot, if you have them:**

- Voltage and current for each PV string. A limited inverter raises string voltage as current falls, while cloud lowers the current and leaves voltage nearly unchanged.
- The database extract for the days around both events.
- House load. A kettle or oven switching on during the event is useful: under an export limit, generation rises to meet it and grid power stays put.

## Issue template

[Open a new issue](https://github.com/JimboHamez/ha_solcast_solar_enhanced/issues/new), paste this in and fill in what you can. "Don't know" is a useful answer.

```markdown
### What happened

<!-- What you saw, what you expected, and when (local time, with UTC offset). -->

### System

- Solcast Solar Enhanced version:
- Solcast PV Forecast version:
- Home Assistant version:
- Inverter make, model and AC rating (kW):
- Arrays (kWp, direction, tilt; one line each):
- Battery (kWh), and max charge power (kW):
- Export limit (kW), and where it is set:
- Any other limit (generation cap, dynamic limit, grid voltage, none known):
- Other software that controls the battery or corrects the forecast:

### Events

| | Start | End | Limited by | How I know |
|---|---|---|---|---|
| Curtailed | | | | |
| Cloudy, not curtailed | | | | |

### Sign conventions

- Grid power is positive when: importing / exporting
- Battery power is positive when: charging / discharging

### Files attached

- [ ] Diagnostics download
- [ ] History export, curtailed event
- [ ] History export, cloudy period
- [ ] Database extract

### Before posting

- [ ] I replaced Solcast resource IDs, serial numbers and identifying names, the same way in every file
- [ ] I searched the files for my name, address, email and coordinates
- [ ] I left times, numbers and `unknown` / `unavailable` states unchanged
- [ ] I have not attached the whole database

### Using this data

- [ ] The cleaned data may be kept in this repository as a test case
```
