#!/usr/bin/env python3
"""Backfill plane-of-array irradiance (GHI/DNI/DHI) onto existing store rows.

The transposition-based PV tuner needs the irradiance components Open-Meteo
provides. New rows collect them live, but rows written before this feature, or while
Open-Meteo could not be reached, have ghi/dni/dhi = 0. This one-pass tool fetches
Open-Meteo history (keyless) for your data's date range and fills those columns in
place. The integration fills a failed slot itself from a later response, but only
within OPENMETEO_CATCHUP_S (48 h); this tool covers anything older.

Runs standalone — no Home Assistant required, stdlib only (urllib + sqlite3). Safe to
re-run; by default it only touches rows still missing irradiance.

Sources (``--source``)
----------------------
``forecast`` (default)
    The historical-forecast API's ``minutely_15`` series: the same models and the same
    15-minute preceding means the live loop reads, reduced exactly as it reduces them
    (the mean of the samples at ``period_end − 15 min`` and ``period_end``). A slot is
    written only when both are present. Measured against what the live loop stored on a
    Melbourne install (277 slots, Nov 2026): GHI mean absolute error 54 W/m², lowest at
    zero time shift, against 87 W/m² for ``archive``.
``archive``
    ERA5 hourly reanalysis, interpolated to each slot's midpoint (period_end − 15 min).
    Reaches further back than the forecast archive, but finalises ~5 days late, so the
    most recent days can come back null and stay 0 until a later run.

Weather (``--weather``)
-----------------------
A slot whose live request failed also lost its cloud cover and temperature. Before
1.16.0b1.dev5 a failed request left the previous reading in place, so those slots
hold the last good value as if it were theirs. ``--weather`` replaces clouds and temp
on every row it fills. Use it only when Open-Meteo is your weather source; with an
OpenWeatherMap key configured, those columns came from OWM and are right.

Irradiance and weather are property-wide, so every site's row at a given timestamp
gets the same values.

Examples
--------
    python tools/backfill_irradiance.py --sqlite config/solcast_solar_enhanced.db \\
        --lat -37.9046 --lon 145.0362 --weather

    # Preview without writing
    python tools/backfill_irradiance.py --sqlite out.db --lat -37.9 --lon 145.0 --dry-run
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import sqlite3
import sys
import types
import urllib.parse
import urllib.request
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT))
# The store module and what it imports are stdlib-only (numpy is optional), but the
# package __init__ imports Home Assistant. Register the package without running it, so
# this tool works on plain Python too. A package already imported is used as it is.
_PKG = "custom_components.solcast_solar_enhanced"
if _PKG not in sys.modules:
    _pkg = types.ModuleType(_PKG)
    _pkg.__path__ = [str(_ROOT / "custom_components" / "solcast_solar_enhanced")]
    sys.modules[_PKG] = _pkg
from custom_components.solcast_solar_enhanced.sqlite_store import (  # noqa: E402
    V2_SCALES,
    read_source,
    sync_v2_from_legacy,
    to_stored,
)

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
VARS = ("shortwave_radiation", "direct_normal_irradiance", "diffuse_radiation", "cloud_cover", "temperature_2m")
KEYS = ("ghi", "dni", "dhi")
WEATHER_KEYS = ("clouds", "temp")
ALL_KEYS = (*KEYS, *WEATHER_KEYS)
CHUNK_DAYS = 365  # split long ranges into yearly archive requests
FORECAST_CHUNK_DAYS = 92  # 15-minute steps are 4x denser than hourly


def fetch_archive(lat: float, lon: float, start: dt.date, end: dt.date) -> list[dict]:
    """Return sorted hourly samples [{epoch, ghi, dni, dhi}] over [start, end]."""
    out: list[dict] = []
    cur = start
    while cur <= end:
        chunk_end = min(cur + dt.timedelta(days=CHUNK_DAYS - 1), end)
        params = urllib.parse.urlencode({
            "latitude": lat, "longitude": lon,
            "start_date": cur.isoformat(), "end_date": chunk_end.isoformat(),
            "hourly": ",".join(VARS), "timezone": "UTC",
        })
        # Fixed https Open-Meteo base + urlencoded lat/lon/dates only (no scheme or host from input);
        # offline CLI, never runs inside Home Assistant.
        with urllib.request.urlopen(f"{ARCHIVE_URL}?{params}", timeout=120) as resp:  # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected
            data = json.load(resp)
        h = data.get("hourly", {})
        times = h.get("time") or []
        for i, t in enumerate(times):
            epoch = int(dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc).timestamp())
            out.append({
                "epoch": epoch,
                **{k: (h.get(v) or [None] * len(times))[i] for k, v in zip(ALL_KEYS, VARS)},
            })
        print(f"  fetched {cur} .. {chunk_end}: {len(times)} hourly samples")
        cur = chunk_end + dt.timedelta(days=1)
    out.sort(key=lambda r: r["epoch"])
    return out


def fetch_forecast(lat: float, lon: float, start: dt.date, end: dt.date) -> dict[int, dict]:
    """Return the historical-forecast ``minutely_15`` samples over [start, end], keyed by epoch."""
    out: dict[int, dict] = {}
    cur = start
    while cur <= end:
        chunk_end = min(cur + dt.timedelta(days=FORECAST_CHUNK_DAYS - 1), end)
        params = urllib.parse.urlencode({
            "latitude": lat, "longitude": lon,
            "start_date": cur.isoformat(), "end_date": chunk_end.isoformat(),
            "minutely_15": ",".join(VARS), "timezone": "UTC",
        })
        # Fixed https Open-Meteo base + urlencoded lat/lon/dates only (no scheme or host from input);
        # offline CLI, never runs inside Home Assistant.
        with urllib.request.urlopen(f"{FORECAST_URL}?{params}", timeout=120) as resp:  # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected.dynamic-urllib-use-detected
            data = json.load(resp)
        m = data.get("minutely_15", {})
        times = m.get("time") or []
        for i, t in enumerate(times):
            epoch = int(dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc).timestamp())
            out[epoch] = {k: (m.get(v) or [None] * len(times))[i] for k, v in zip(ALL_KEYS, VARS)}
        print(f"  fetched {cur} .. {chunk_end}: {len(times)} 15-minute samples")
        cur = chunk_end + dt.timedelta(days=1)
    return out


def half_hour_mean(samples: dict[int, dict], period_end: int, keys: tuple[str, ...]) -> dict | None:
    """The live loop's reduction: mean of the samples at period_end − 15 min and period_end.

    Each is the mean of the 15 minutes before its timestamp, so together they tile the
    slot. ``None`` unless both are present with every key, since one alone would weight
    the slot toward one end.
    """
    pair = (samples.get(period_end - 900), samples.get(period_end))
    if any(p is None or any(p.get(k) is None for k in keys) for p in pair):
        return None
    return {k: (pair[0][k] + pair[1][k]) / 2 for k in keys}


def interp(series: list[dict], epochs: list[int], t: int, keys: tuple[str, ...] = KEYS) -> dict | None:
    """Linear interpolation of each component at instant ``t`` (None if unusable)."""
    i = bisect.bisect_left(epochs, t)
    if i <= 0:
        lo = hi = series[0]
    elif i >= len(series):
        lo = hi = series[-1]
    else:
        lo, hi = series[i - 1], series[i]
    span = hi["epoch"] - lo["epoch"]
    f = (t - lo["epoch"]) / span if span else 0.0
    res = {}
    for k in keys:
        a, b = lo.get(k), hi.get(k)
        if a is None and b is None:
            return None
        if a is None:
            res[k] = b
        elif b is None:
            res[k] = a
        else:
            res[k] = a + f * (b - a)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sqlite", required=True, help="path to solcast_solar_enhanced.db")
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    ap.add_argument("--all-rows", action="store_true",
                    help="overwrite even rows that already have irradiance (default: only ghi=0 rows)")
    ap.add_argument("--source", choices=("forecast", "archive"), default="forecast",
                    help="forecast: 15-minute data as the live loop reads it (default); archive: ERA5 hourly")
    ap.add_argument("--weather", action="store_true",
                    help="also replace clouds and temp on the rows filled (only if Open-Meteo is your weather source)")
    args = ap.parse_args()
    keys = ALL_KEYS if args.weather else KEYS

    conn = sqlite3.connect(args.sqlite)
    conn.row_factory = sqlite3.Row
    # A compacted (schema v3) store has no legacy table: the irradiance lives once per
    # slot in slot_property, as scaled integers. Otherwise write the legacy table and
    # carry the change into v2 afterwards (schema v2, dual-writing).
    compacted = read_source(conn) == "slot_rows" and not conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'solcast_data'"
    ).fetchone()
    table = "slot_property" if compacted else "solcast_data"

    def stored(name: str, value: float) -> float:
        # Clouds are whole percent, truncated, as the live write stores them.
        if name == "clouds":
            return int(value)
        return to_stored(value, 0.0, V2_SCALES[name]) if compacted else round(value, 2)

    rng = conn.execute(f"SELECT MIN(period_end_epoch) a, MAX(period_end_epoch) b FROM {table}").fetchone()
    if not rng or rng["a"] is None:
        print("No rows in store — nothing to backfill.")
        return 0
    start = dt.datetime.fromtimestamp(rng["a"] - 1800, tz=dt.timezone.utc).date()
    end = dt.datetime.fromtimestamp(rng["b"], tz=dt.timezone.utc).date()
    print(f"Store spans {start} .. {end}. Fetching Open-Meteo {args.source} data at {args.lat},{args.lon} ...")
    if args.source == "forecast":
        samples = fetch_forecast(args.lat, args.lon, start, end)
        if not samples:
            print("Open-Meteo returned no data.")
            return 1

        def slot_values(ep: int) -> dict | None:
            return half_hour_mean(samples, ep, keys)
    else:
        series = fetch_archive(args.lat, args.lon, start, end)
        if not series:
            print("Archive returned no data.")
            return 1
        epochs = [r["epoch"] for r in series]

        def slot_values(ep: int) -> dict | None:
            vals = interp(series, epochs, ep - 900, keys)  # midpoint
            return None if vals is None or any(vals.get(k) is None for k in keys) else vals

    # Distinct timestamps (all sites at one epoch share the property-wide irradiance).
    missing = "ghi = 0 AND dni = 0 AND dhi = 0"
    where = "" if args.all_rows else f" WHERE {missing}"
    rows = conn.execute(f"SELECT DISTINCT period_end_epoch FROM {table}{where}").fetchall()
    print(f"{len(rows)} timestamp(s) to fill ({'all rows' if args.all_rows else 'missing only'}).")

    sets = ", ".join(f"{k}=?" for k in keys)
    if args.weather and not compacted:
        sets += ", description='open-meteo'"
    updated, skipped = 0, 0
    for r in rows:
        ep = int(r["period_end_epoch"])
        vals = slot_values(ep)
        if vals is None:
            skipped += 1
            continue
        if not args.dry_run:
            conn.execute(
                f"UPDATE {table} SET {sets} WHERE period_end_epoch=?" + ("" if args.all_rows else f" AND {missing}"),
                (*(stored(k, vals[k]) for k in keys), ep),
            )
        updated += 1
    if not args.dry_run:
        conn.commit()
        if not compacted:
            # Schema v2 during the soak: readers go through the v2 view, so the new
            # values have to reach the v2 tables as well.
            sync_v2_from_legacy(conn, refresh=keys)
    conn.close()
    print(f"{'Would update' if args.dry_run else 'Updated'} {updated} timestamp(s); "
          f"{skipped} had no {args.source} coverage (left as they were).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
