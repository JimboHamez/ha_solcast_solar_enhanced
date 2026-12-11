# Standalone tools

← [Back to the README](../README.md) · [All guides](README.md)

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

## Going back to an older version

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

## Backfill irradiance

`tools/backfill_irradiance.py` fills the `ghi`/`dni`/`dhi` columns on existing rows from Open-Meteo's free history, so transposition-based tilt tuning is useful immediately instead of waiting months for fresh data to accumulate. Safe to re-run (fills only rows still missing irradiance). Needs only plain Python 3, but run it from a checkout of this repository: it reads the store through the integration's own storage module.

```bash
python tools/backfill_irradiance.py --sqlite config/solcast_solar_enhanced.db \
    --lat -37.9046 --lon 145.0362 --weather
```

- **`--source forecast`** (the default) reads the same 15-minute data the integration collects live, averaged the same way. **`--source archive`** reads ERA5 hourly reanalysis instead: it reaches further back but matched live values less closely (GHI error 87 W/m² against 54).
- **`--weather`** also replaces cloud cover and temperature on the rows it fills. Use it only when Open-Meteo is your weather source. With an OpenWeatherMap key configured, leave it off: those values came from OpenWeatherMap.

The integration also fills gaps itself. If an Open-Meteo request fails, the next successful one fills every daylight half-hour it missed in the last 48 hours. The tool is for anything older, or for an install that ran without Open-Meteo.
