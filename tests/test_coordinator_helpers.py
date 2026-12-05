"""Targeted tests for SolcastEnhancedCoordinator helper methods and sensor
properties — the pure/lightly-coupled paths that the orchestration-focused
suite leaves uncovered (forecast-slot matching, base-entry reads, energy-counter
edge cases, telemetry/tuning/dampening properties, force-* services)."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import issue_registry as ir

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.solcast_solar_enhanced.coordinator import SolcastEnhancedCoordinator
from custom_components.solcast_solar_enhanced.pv_tuning import panel_azimuth_to_solcast
from custom_components.solcast_solar_enhanced.const import (
    BASE_DOMAIN,
    CONF_AUTO_DAMPENING,
    CONF_AUTO_TUNING,
    CONF_AZIMUTH,
    CONF_BATTERY_CHARGE_SENSOR,
    CONF_BATTERY_ENABLED,
    CONF_BATTERY_MODE,
    CONF_BATTERY_NET_SENSOR,
    CONF_BATTERY_REVERSE_SIGN,
    CONF_BATTERY_STAT_SENSOR,
    CONF_CAPACITY_KW,
    CONF_DAMPENING_GATE,
    CONF_DB_ENABLED,
    CONF_DB_RETENTION_DAYS,
    CONF_EXPORT_LIMIT_KW,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_OPENMETEO_ENABLED,
    CONF_PV_ACTUAL_SENSOR,
    CONF_PV_EXPORT_SENSOR,
    CONF_SITE_GROUPS,
    CONF_TILT,
    DAMPENING_GATE_MIN_RECORDS,
    DEFAULT_CAPACITY_KW,
    DEFAULT_CLOUD_THRESHOLD,
    DEFAULT_KT_THRESHOLD,
    DEFAULT_SITE_ID,
    DOMAIN,
    ISSUE_CAPACITY_LOOKS_DC,
    KT_GHI_CS_FLOOR,
    KT_ZENITH_MAX,
    OPENMETEO_CATCHUP_S,
    UPDATE_INTERVAL_MINUTES,
)

FORECAST_SENSOR = "sensor.solcast_pv_forecast_forecast_today"


@pytest.fixture
def coordinator(hass, mock_config_entry):
    mock_config_entry.add_to_hass(hass)
    return SolcastEnhancedCoordinator(hass, mock_config_entry)


def _base_entry(hass, options):
    MockConfigEntry(domain=BASE_DOMAIN, options=options, entry_id="base").add_to_hass(hass)


# ---------------------------------------------------------------------------
# _period_start_epoch — every accepted/rejected input form
# ---------------------------------------------------------------------------

def test_period_start_epoch_aware_datetime():
    dt = datetime(2026, 6, 9, 0, 0, tzinfo=timezone.utc)
    assert SolcastEnhancedCoordinator._period_start_epoch(dt) == dt.timestamp()


def test_period_start_epoch_naive_assumed_utc():
    naive = datetime(2026, 6, 9, 0, 0)
    expected = naive.replace(tzinfo=timezone.utc).timestamp()
    assert SolcastEnhancedCoordinator._period_start_epoch(naive) == expected


def test_period_start_epoch_iso_string():
    got = SolcastEnhancedCoordinator._period_start_epoch("2026-06-09T00:00:00+00:00")
    assert got == datetime(2026, 6, 9, tzinfo=timezone.utc).timestamp()


def test_period_start_epoch_epoch_number():
    assert SolcastEnhancedCoordinator._period_start_epoch(1_700_000_000) == 1_700_000_000.0
    assert SolcastEnhancedCoordinator._period_start_epoch(1700.5) == 1700.5


@pytest.mark.parametrize("bad", [None, "", "not-a-date", object(), ["list"]])
def test_period_start_epoch_rejects(bad):
    assert SolcastEnhancedCoordinator._period_start_epoch(bad) is None


# ---------------------------------------------------------------------------
# _forecast_slot / _total_/_site_forecast_for_period
# ---------------------------------------------------------------------------

def _set_forecast(hass, attr, entries):
    hass.states.async_set(FORECAST_SENSOR, "5.0", {attr: entries})


async def test_forecast_slot_no_sensor(hass, coordinator):
    assert coordinator._forecast_slot("detailedForecast", 1_700_000_000) == (0.0, 0.0, 0.0)


async def test_forecast_slot_missing_attr(hass, coordinator):
    hass.states.async_set(FORECAST_SENSOR, "5.0", {})
    assert coordinator._forecast_slot("detailedForecast", 1_700_000_000) == (0.0, 0.0, 0.0)


async def test_forecast_slot_matches_nearest(hass, coordinator):
    start = datetime(2026, 6, 9, 2, 0, tzinfo=timezone.utc)
    epoch = int(start.timestamp())
    _set_forecast(hass, "detailedForecast", [
        {"period_start": start - timedelta(minutes=30), "pv_estimate": 1.0},
        {"period_start": start, "pv_estimate": 3.0, "pv_estimate10": 2.0, "pv_estimate90": 4.0},
    ])
    assert coordinator._total_forecast_for_period(epoch) == (3.0, 2.0, 4.0)


async def test_forecast_slot_skips_unparseable_period(hass, coordinator):
    start = datetime(2026, 6, 9, 2, 0, tzinfo=timezone.utc)
    epoch = int(start.timestamp())
    _set_forecast(hass, "detailedForecast", [
        {"period_start": "garbage", "pv_estimate": 9.0},  # ts None → skipped
        {"period_start": start, "pv_estimate": 3.0},
    ])
    assert coordinator._total_forecast_for_period(epoch)[0] == 3.0


async def test_forecast_slot_out_of_window_zeroes(hass, coordinator):
    start = datetime(2026, 6, 9, 2, 0, tzinfo=timezone.utc)
    far = int(start.timestamp()) + 100_000  # >900s from any entry
    _set_forecast(hass, "detailedForecast", [{"period_start": start, "pv_estimate": 3.0}])
    assert coordinator._forecast_slot("detailedForecast", far) == (0.0, 0.0, 0.0)


async def test_forecast_slot_bad_value_coerces_zero(hass, coordinator):
    start = datetime(2026, 6, 9, 2, 0, tzinfo=timezone.utc)
    epoch = int(start.timestamp())
    _set_forecast(hass, "detailedForecast", [
        {"period_start": start, "pv_estimate": "oops", "pv_estimate10": None},
    ])
    assert coordinator._forecast_slot("detailedForecast", epoch) == (0.0, 0.0, 0.0)


async def test_site_forecast_underscore_fallback(hass, coordinator):
    start = datetime(2026, 6, 9, 2, 0, tzinfo=timezone.utc)
    epoch = int(start.timestamp())
    # Only the underscore variant present → fallback path is exercised.
    _set_forecast(hass, "detailedForecast_abcd-1234", [
        {"period_start": start, "pv_estimate": 2.5},
    ])
    assert coordinator._site_forecast_for_period("abcd-1234", epoch)[0] == 2.5


# ---------------------------------------------------------------------------
# _resolve_base_forecast_entity — language-independent base sensor lookup (#41)
# ---------------------------------------------------------------------------

# On non-English installs the base slugifies its sensor object_id from the
# translated name, so the English id does not exist. E.g. German.
LOCALIZED_FORECAST_SENSOR = "sensor.solcast_pv_prognose_prognose_heute"


async def test_forecast_slot_resolves_localized_sensor(hass, coordinator):
    # The English id is absent; only a localized entity carrying the untranslated
    # detailedForecast attribute exists. The slot must still be found (issue #41).
    start = datetime(2026, 6, 9, 2, 0, tzinfo=timezone.utc)
    epoch = int(start.timestamp())
    hass.states.async_set(
        LOCALIZED_FORECAST_SENSOR,
        "5.0",
        {"detailedForecast": [{"period_start": start, "pv_estimate": 3.0}]},
    )
    assert coordinator._forecast_slot("detailedForecast", epoch)[0] == 3.0
    assert coordinator._base_forecast_entity_id == LOCALIZED_FORECAST_SENSOR


async def test_resolve_base_forecast_entity_none_before_first_poll(hass, coordinator):
    # No sensor carries detailedForecast yet → resolver returns None (not a guess).
    assert coordinator._resolve_base_forecast_entity() is None


async def test_resolve_base_forecast_entity_reresolves_when_stale(hass, coordinator):
    # A cached id that later loses its detailedForecast attribute is re-resolved.
    start = datetime(2026, 6, 9, 2, 0, tzinfo=timezone.utc)
    _set_forecast(hass, "detailedForecast", [{"period_start": start, "pv_estimate": 1.0}])
    assert coordinator._resolve_base_forecast_entity() == FORECAST_SENSOR
    # Canonical sensor drops its attribute; a localized one takes over.
    hass.states.async_set(FORECAST_SENSOR, "5.0", {})
    hass.states.async_set(LOCALIZED_FORECAST_SENSOR, "5.0", {"detailedForecast": []})
    assert coordinator._resolve_base_forecast_entity() == LOCALIZED_FORECAST_SENSOR


# ---------------------------------------------------------------------------
# Base config-entry reads
# ---------------------------------------------------------------------------

async def test_read_base_auto_dampen_true(hass, coordinator):
    _base_entry(hass, {"auto_dampen": True})
    assert coordinator._read_base_auto_dampen() is True


async def test_read_base_auto_dampen_false_when_unset(hass, coordinator):
    _base_entry(hass, {})
    assert coordinator._read_base_auto_dampen() is False


async def test_read_base_export_limit_watts_scaled(hass, coordinator):
    _base_entry(hass, {"site_export_limit": 5000})  # Watts → 5 kW
    assert coordinator._read_base_export_limit() == pytest.approx(5.0)


async def test_read_base_export_limit_kw_passthrough(hass, coordinator):
    _base_entry(hass, {"site_export_limit": 8})  # already kW (<=100)
    assert coordinator._read_base_export_limit() == pytest.approx(8.0)


async def test_read_base_export_limit_unset(hass, coordinator):
    _base_entry(hass, {"site_export_limit": ""})
    assert coordinator._read_base_export_limit() is None


@pytest.mark.parametrize("raw", [0.0, 0, "0", "0.0"])
async def test_read_base_export_limit_zero_is_unset(hass, coordinator, raw):
    """The base writes 0.0 into every new entry, so 0 is its "unset", not a limit."""
    _base_entry(hass, {"site_export_limit": raw})
    assert coordinator._read_base_export_limit() is None


async def test_resolve_export_limit_base_zero_falls_back_to_manual(hass, coordinator):
    """A fresh base install keeps 0.0, and the manual limit must still apply.

    Seen live on 4 Dec 2026: after a reinstall of the base every row was stamped
    with an unknown limit, although 5 kW was set in this integration.
    """
    _base_entry(hass, {"site_export_limit": 0.0})
    assert coordinator._resolve_export_limit({CONF_EXPORT_LIMIT_KW: 5.0}) == pytest.approx(5.0)


async def test_resolve_export_limit_base_wins_when_set(hass, coordinator):
    _base_entry(hass, {"site_export_limit": 4.0})
    assert coordinator._resolve_export_limit({CONF_EXPORT_LIMIT_KW: 5.0}) == pytest.approx(4.0)


async def test_resolve_export_limit_none_set_is_zero(hass, coordinator):
    _base_entry(hass, {"site_export_limit": 0.0})
    assert coordinator._resolve_export_limit({}) == 0.0


# ---------------------------------------------------------------------------
# _read_battery — stat precedence + raw fallback modes
# ---------------------------------------------------------------------------

async def test_read_battery_stat_precedence(hass, coordinator):
    hass.states.async_set("sensor.batt_stat", "1.2")
    opts = {CONF_BATTERY_STAT_SENSOR: "sensor.batt_stat"}
    assert coordinator._read_battery(opts, 1_700_000_000) == pytest.approx(1.2)


async def test_read_battery_net_fallback(hass, coordinator):
    hass.states.async_set("sensor.batt_net", "0.8")
    opts = {
        CONF_BATTERY_STAT_SENSOR: "",
        CONF_BATTERY_ENABLED: True,
        CONF_BATTERY_MODE: "net",
        CONF_BATTERY_NET_SENSOR: "sensor.batt_net",
    }
    assert coordinator._read_battery(opts, 1_700_000_000) == pytest.approx(0.8)


async def test_read_battery_separate_charge_mode(hass, coordinator):
    hass.states.async_set("sensor.batt_charge", "0.5")
    opts = {
        CONF_BATTERY_STAT_SENSOR: "",
        CONF_BATTERY_ENABLED: True,
        CONF_BATTERY_MODE: "separate",
        CONF_BATTERY_CHARGE_SENSOR: "sensor.batt_charge",
    }
    assert coordinator._read_battery(opts, 1_700_000_000) == pytest.approx(0.5)


async def test_read_battery_disabled_zero(hass, coordinator):
    assert coordinator._read_battery({CONF_BATTERY_STAT_SENSOR: ""}, 1_700_000_000) == 0.0


async def test_read_battery_converts_a_watt_sensor_to_kw(hass, coordinator):
    """A W sensor is read in kW, not stored 1000x too large (discussion #104)."""
    hass.states.async_set("sensor.batt_stat", "1500", {"unit_of_measurement": "W"})
    opts = {CONF_BATTERY_STAT_SENSOR: "sensor.batt_stat"}
    assert coordinator._read_battery(opts, 1_700_000_000) == pytest.approx(1.5)


async def test_read_battery_reverse_sign_reads_negative_as_charging(hass, coordinator):
    """With the sign reversed, a sensor that is negative while charging reads as charge."""
    hass.states.async_set("sensor.batt_stat", "-1200", {"unit_of_measurement": "W"})
    opts = {CONF_BATTERY_STAT_SENSOR: "sensor.batt_stat", CONF_BATTERY_REVERSE_SIGN: True}
    assert coordinator._read_battery(opts, 1_700_000_000) == pytest.approx(1.2)


async def test_read_battery_reverse_sign_never_books_discharge_as_charge(hass, coordinator):
    """The old clamp ran before the sign was known, so a reversed sensor's discharge read as charge.

    Here the sensor is positive while *discharging*. With the flip applied before
    the clamp, both the averaged and the net path read 0.
    """
    hass.states.async_set("sensor.batt_stat", "900", {"unit_of_measurement": "W"})
    hass.states.async_set("sensor.batt_net", "0.9", {"unit_of_measurement": "kW"})
    opts = {
        CONF_BATTERY_STAT_SENSOR: "sensor.batt_stat",
        CONF_BATTERY_REVERSE_SIGN: True,
        CONF_BATTERY_ENABLED: True,
        CONF_BATTERY_MODE: "net",
        CONF_BATTERY_NET_SENSOR: "sensor.batt_net",
    }
    assert coordinator._read_battery(opts, 1_700_000_000) == 0.0


async def test_read_battery_reverse_sign_applies_to_the_net_fallback(hass, coordinator):
    """A reversed net sensor's charging (negative) reaches the fallback as positive kW."""
    hass.states.async_set("sensor.batt_net", "-750", {"unit_of_measurement": "W"})
    opts = {
        CONF_BATTERY_STAT_SENSOR: "",
        CONF_BATTERY_REVERSE_SIGN: True,
        CONF_BATTERY_ENABLED: True,
        CONF_BATTERY_MODE: "net",
        CONF_BATTERY_NET_SENSOR: "sensor.batt_net",
    }
    assert coordinator._read_battery(opts, 1_700_000_000) == pytest.approx(0.75)


async def test_read_battery_ignores_an_energy_unit_on_a_power_field(hass, coordinator):
    """A kWh total on the averaged field is not a power reading, so the fallback is used."""
    hass.states.async_set("sensor.batt_stat", "4321.0", {"unit_of_measurement": "kWh"})
    hass.states.async_set("sensor.batt_net", "0.4", {"unit_of_measurement": "kW"})
    opts = {
        CONF_BATTERY_STAT_SENSOR: "sensor.batt_stat",
        CONF_BATTERY_ENABLED: True,
        CONF_BATTERY_MODE: "net",
        CONF_BATTERY_NET_SENSOR: "sensor.batt_net",
    }
    assert coordinator._read_battery(opts, 1_700_000_000) == pytest.approx(0.4)


async def test_read_battery_separate_mode_reads_a_charge_energy_counter(hass, coordinator):
    """A charge-only kWh counter is read as average kW over the interval, like the PV inputs."""
    now = 1_700_001_800
    opts = {
        CONF_BATTERY_STAT_SENSOR: "",
        CONF_BATTERY_ENABLED: True,
        CONF_BATTERY_MODE: "separate",
        CONF_BATTERY_CHARGE_SENSOR: "sensor.batt_charged",
    }
    hass.states.async_set("sensor.batt_charged", "10.0", {"unit_of_measurement": "kWh"})
    assert coordinator._read_battery(opts, now - UPDATE_INTERVAL_MINUTES * 60) == 0.0  # Seeds the baseline.
    hass.states.async_set("sensor.batt_charged", "11.0", {"unit_of_measurement": "kWh"})
    assert coordinator._read_battery(opts, now) == pytest.approx(1.0 / (UPDATE_INTERVAL_MINUTES / 60.0))


# ---------------------------------------------------------------------------
# _read_forecast_from_base
# ---------------------------------------------------------------------------

async def test_read_forecast_from_base_coordinator(hass, coordinator):
    base = type("C", (), {"data": {
        "forecast_now": 2.5, "forecast_today": 18.0,
        "pv_estimate": 3.0, "pv_estimate10": 2.0, "pv_estimate90": 4.0,
    }})()
    assert coordinator._read_forecast_from_base(base) == (2.5, 18.0, 3.0, 2.0, 4.0)


async def test_read_forecast_from_base_fallback_to_sensor(hass, coordinator):
    # No base data → fallback reads the kWh sensor + detailedForecast slot. The
    # sensor is located by its (untranslated) detailedForecast attribute, which
    # the real base forecast-today sensor always carries (issue #41 resolver).
    hass.states.async_set(FORECAST_SENSOR, "20.0", {"detailedForecast": []})
    fn, ft, *rest = coordinator._read_forecast_from_base(None)
    assert ft == pytest.approx(20.0)
    assert rest == [0.0, 0.0, 0.0]


# ---------------------------------------------------------------------------
# _read_pv_value — energy-counter edge cases
# ---------------------------------------------------------------------------

async def test_read_pv_value_no_entity(hass, coordinator):
    assert coordinator._read_pv_value("", "auto", "k", 1000) == (0.0, None)


async def test_read_pv_value_unavailable(hass, coordinator):
    hass.states.async_set("sensor.pv", "unavailable")
    assert coordinator._read_pv_value("sensor.pv", "auto", "k", 1000) == (0.0, None)


async def test_read_pv_value_non_numeric(hass, coordinator):
    hass.states.async_set("sensor.pv", "n/a", {"unit_of_measurement": "kWh"})
    assert coordinator._read_pv_value("sensor.pv", "auto", "k", 1000) == (0.0, None)


async def test_read_pv_value_first_read_seeds(hass, coordinator):
    hass.states.async_set("sensor.pv", "10.0", {"unit_of_measurement": "kWh"})
    val, start = coordinator._read_pv_value("sensor.pv", "auto", "k", 1000)
    assert (val, start) == (0.0, None)
    assert coordinator._energy_baselines["k"]["value"] == pytest.approx(10.0)


async def test_read_pv_value_energy_delta_avg_kw(hass, coordinator):
    now = 1_700_001_800
    prev = now - UPDATE_INTERVAL_MINUTES * 60  # exactly one interval earlier
    coordinator._energy_baselines["k"] = {"value": 10.0, "epoch": prev}
    hass.states.async_set("sensor.pv", "12.0", {"unit_of_measurement": "kWh"})
    val, start = coordinator._read_pv_value("sensor.pv", "auto", "k", now)
    # 2 kWh over 0.5 h → 4 kW
    assert val == pytest.approx(2.0 / (UPDATE_INTERVAL_MINUTES / 60.0))
    assert start == prev


async def test_read_pv_value_counter_reset_skipped(hass, coordinator):
    now = 1_700_001_800
    coordinator._energy_baselines["k"] = {"value": 50.0, "epoch": now - 1800}
    hass.states.async_set("sensor.pv", "5.0", {"unit_of_measurement": "kWh"})  # dropped
    assert coordinator._read_pv_value("sensor.pv", "auto", "k", now) == (0.0, None)


async def test_read_pv_value_zero_dt_skipped(hass, coordinator):
    now = 1_700_001_800
    coordinator._energy_baselines["k"] = {"value": 10.0, "epoch": now}  # dt == 0
    hass.states.async_set("sensor.pv", "11.0", {"unit_of_measurement": "kWh"})
    assert coordinator._read_pv_value("sensor.pv", "auto", "k", now) == (0.0, None)


async def test_read_pv_value_power_mode_direct(hass, coordinator):
    hass.states.async_set("sensor.pv", "3500", {"unit_of_measurement": "W"})
    val, start = coordinator._read_pv_value("sensor.pv", "auto", "k", 1000)
    assert val == pytest.approx(3.5)  # 3500 W → 3.5 kW
    assert start is None


async def test_save_baselines_clears_dirty(hass, coordinator):
    coordinator._baselines_dirty = True
    coordinator._store = type("S", (), {"async_save": AsyncMock()})()
    await coordinator._save_baselines()
    assert coordinator._baselines_dirty is False


# ---------------------------------------------------------------------------
# Orientation-divergence gate helpers
# ---------------------------------------------------------------------------

def test_angle_diff_wraps():
    assert SolcastEnhancedCoordinator._angle_diff(350, 10) == pytest.approx(-20)
    assert SolcastEnhancedCoordinator._angle_diff(10, 350) == pytest.approx(20)


async def test_orientation_diverged_none_when_no_result(coordinator):
    assert coordinator._orientation_diverged(None, 20.0, 0.0) is None


async def test_orientation_diverged_none_below_min_records(coordinator):
    res = {"tilt": 50.0, "azimuth": 90.0, "n_records": DAMPENING_GATE_MIN_RECORDS - 1}
    assert coordinator._orientation_diverged(res, 20.0, 0.0) is None


async def test_orientation_diverged_flags_large_delta(coordinator):
    res = {"tilt": 55.0, "azimuth": 80.0, "n_records": DAMPENING_GATE_MIN_RECORDS + 10}
    div = coordinator._orientation_diverged(res, 20.0, 0.0)
    assert div is not None and div["tilt_delta"] == pytest.approx(35.0)


async def test_orientation_diverged_none_when_aligned(coordinator):
    res = {"tilt": 20.4, "azimuth": 0.3, "n_records": DAMPENING_GATE_MIN_RECORDS + 10}
    assert coordinator._orientation_diverged(res, 20.0, 0.0) is None


async def test_site_orientation_seed_unknown_site_uses_opts(coordinator):
    coordinator._sites = []
    tilt, az = coordinator._site_orientation_seed("missing", {CONF_TILT: 33.0, CONF_AZIMUTH: 12.0})
    assert tilt == pytest.approx(33.0)
    assert az == pytest.approx(12.0)


async def test_site_orientation_seed_uses_site_geometry(coordinator):
    coordinator._sites = [{"resource_id": "r1", "tilt": 25.0, "azimuth": 90.0}]
    tilt, az = coordinator._site_orientation_seed("r1", {})
    assert tilt == pytest.approx(25.0)
    # azimuth 90 (N-zero/E-neg) → compass 270 → internal -90
    assert az == pytest.approx(-90.0)


# ---------------------------------------------------------------------------
# _configured_site_ids
# ---------------------------------------------------------------------------

def test_configured_site_ids_dedupes_strings_and_group():
    groups = [
        {"site": "g1", "strings": [{"site": "s1"}, {"site": "s2"}]},
        {"site": "s1"},  # duplicate, dropped
        {"strings": [{"site": "s3"}]},
    ]
    assert SolcastEnhancedCoordinator._configured_site_ids(groups) == ["s1", "s2", "g1", "s3"]


# ---------------------------------------------------------------------------
# DC-telemetry shaping
# ---------------------------------------------------------------------------

def test_dc_telemetry_summary_shape():
    out = SolcastEnhancedCoordinator._dc_telemetry_summary(
        (414.0, 3.1, 410.0, 0.3), {"r1": (414.0, 3.1, 410.0, 0.3)}
    )
    assert out["mppt1_voltage"] == 414.0
    assert out["mppt2_current"] == 0.3
    assert out["max_voltage"] == 414.0
    assert out["sites"]["r1"]["mppt2_voltage"] == 410.0


async def test_read_site_dc_telemetry(hass, coordinator):
    hass.states.async_set("sensor.v1", "414")
    hass.states.async_set("sensor.i1", "3.1")
    opts = {CONF_SITE_GROUPS: [{
        "site": "r1",
        "mppts": [{"voltage_sensor": "sensor.v1", "current_sensor": "sensor.i1"}],
    }]}
    out = coordinator._read_site_dc_telemetry(opts, {})
    assert out["r1"][0] == pytest.approx(414.0)
    assert out["r1"][1] == pytest.approx(3.1)


# ---------------------------------------------------------------------------
# Tuning / dampening sensor properties
# ---------------------------------------------------------------------------

async def test_tuning_properties_none_without_result(coordinator):
    assert coordinator.tuning_tilt is None
    assert coordinator.tuning_azimuth is None
    assert coordinator.tuning_rmse is None
    assert coordinator.tuning_export_excluded == 0
    assert coordinator.tuning_extra == {}


async def test_tuning_properties_with_result(coordinator):
    coordinator._tuning_result = {
        "tilt": 22.0, "azimuth": -30.0, "rmse_kw": 0.42,
        "n_records": 120, "export_limited_excluded": 7,
    }
    assert coordinator.tuning_tilt == 22.0
    assert coordinator.tuning_rmse == 0.42
    assert coordinator.tuning_export_excluded == 7
    assert coordinator.tuning_azimuth == pytest.approx(panel_azimuth_to_solcast(-30.0))
    extra = coordinator.tuning_extra
    assert extra["n_records"] == 120
    assert extra["azimuth"] == pytest.approx(panel_azimuth_to_solcast(-30.0))


async def test_tuning_extra_includes_per_site(coordinator):
    coordinator._site_tuning_results = {
        "r1": {"name": "Home", "tilt": 24.75, "azimuth": -7.0, "rmse_kw": 0.3, "n_records": 90},
    }
    per_site = coordinator.tuning_extra["per_site"]
    assert per_site[0]["resource_id"] == "r1"
    assert per_site[0]["name"] == "Home"
    assert per_site[0]["tilt"] == pytest.approx(24.75)


async def test_dampening_properties(coordinator):
    def slot(factor, source):
        return {
            "factor": factor, "alpha": 0.5, "source": source,
            "quality_records": 4.0, "avg_quality": 0.9,
            "clipped_excluded": 1, "forecast_clipped": 0,
        }
    # 48 half-hour slots: 2 carrying real data, rest night. The property counts
    # qualifying *slots* (source not night/no_data), so 2 → 2.
    table = [slot(0.8, "db_blended"), slot(0.8, "db_blended")]
    table += [slot(1.0, "night") for _ in range(46)]
    coordinator._dampening_table = table

    assert coordinator.dampening_hours_with_db == 2
    attrs = coordinator.dampening_attributes
    assert attrs["hour_00_factor"] == pytest.approx(0.8)
    assert attrs["hour_00_source"] == "db_blended"
    assert attrs["hour_00_clipped_excluded"] == 2
    assert attrs["overall_source"] == "db_blended"
    assert attrs["orientation_diverged"] is False
    # Nothing was export-capped, so the key stays off the attributes entirely.
    assert "hour_00_export_capped" not in attrs


async def test_dampening_attributes_report_export_capped_records(coordinator):
    """A curtailing site's neutral hour is otherwise unexplainable from the sensor:
    the count says the records were export-capped (issue #86), not unshaded."""
    def slot(capped):
        return {
            "factor": 1.0, "alpha": 0.5, "source": "db_blended",
            "quality_records": 4.0, "avg_quality": 0.9,
            "clipped_excluded": 0, "forecast_clipped": capped,
            "export_capped": capped,
        }
    coordinator._dampening_table = [slot(3), slot(5)] + [
        {"factor": 1.0, "alpha": 0.0, "source": "night"} for _ in range(46)
    ]
    attrs = coordinator.dampening_attributes
    assert attrs["hour_00_export_capped"] == 8


# ---------------------------------------------------------------------------
# force-* service entrypoints
# ---------------------------------------------------------------------------

async def test_async_force_pv_tuning_invokes_run(hass, coordinator):
    coordinator.data = {}
    with patch.object(coordinator, "_run_tuning", new=AsyncMock()) as run:
        await coordinator.async_force_pv_tuning()
        run.assert_awaited_once()


async def test_async_force_dampening_invokes_run(hass, coordinator):
    coordinator.data = {}
    with patch.object(coordinator, "_run_dampening", new=AsyncMock()) as run:
        await coordinator.async_force_dampening_update()
        run.assert_awaited_once()


def _open_meteo(*responses: dict) -> SimpleNamespace:
    """An Open-Meteo client stand-in: each call returns the next response for every epoch asked for."""
    queue = list(responses)

    async def intervals(epochs):
        got = queue.pop(0) if len(queue) > 1 else queue[0]
        return {e: dict(got) for e in epochs}

    return SimpleNamespace(async_get_intervals=AsyncMock(side_effect=intervals))


async def test_async_force_fetch_weather_uses_owm(hass, coordinator):
    coordinator.data = {}
    coordinator._owm = type("O", (), {"async_fetch": AsyncMock(return_value={"temp": 9, "clouds": 50, "description": "x"})})()
    await coordinator.async_force_fetch_weather()
    assert coordinator._weather["clouds"] == 50


async def test_async_force_fetch_weather_refreshes_open_meteo_too(hass, coordinator):
    """The action must cover the keyless default source, not just OWM.

    Open-Meteo is on by default and OWM is optional, so an action that only ever
    touched OWM did nothing at all on a typical install.
    """
    coordinator.data = {}
    coordinator._owm = None
    fetched = {"ghi": 720.0, "dni": 810.0, "dhi": 95.0, "clouds": 12, "temp": 18.5}
    coordinator._openmeteo = _open_meteo(fetched)

    await coordinator.async_force_fetch_weather()

    assert coordinator._irradiance == {"ghi": 720.0, "dni": 810.0, "dhi": 95.0}
    # With no OWM key, Open-Meteo doubles as the cloud/temperature source.
    assert coordinator._weather == {"temp": 18.5, "clouds": 12, "description": "open-meteo"}


async def test_open_meteo_does_not_displace_a_configured_owm_reading(hass, coordinator):
    """OWM keeps precedence for the weather fields when both sources are enabled."""
    coordinator.data = {}
    coordinator._owm = SimpleNamespace(
        async_fetch=AsyncMock(return_value={"temp": 9.0, "clouds": 88, "description": "owm"})
    )
    coordinator._openmeteo = _open_meteo({"ghi": 400.0, "dni": 0.0, "dhi": 400.0, "clouds": 12, "temp": 18.5})

    await coordinator.async_force_fetch_weather()

    assert coordinator._weather["description"] == "owm"
    assert coordinator._weather["clouds"] == 88
    # Irradiance still comes from Open-Meteo — OWM has none.
    assert coordinator._irradiance["ghi"] == 400.0


_FAILED = {"ghi": None, "dni": None, "dhi": None, "clouds": None, "temp": None}


async def test_a_failed_open_meteo_request_leaves_the_weather_unknown_not_stale(hass, coordinator):
    """Without OWM, a failed request must not leave the last reading in place.

    It used to: the last good clouds/temp were stored on every slot until the next
    success (a live store held 96% / 11.5 °C all day on a clear 18 Nov 2026).
    """
    coordinator.data = {}
    coordinator._owm = None
    coordinator._openmeteo = _open_meteo({"ghi": 720.0, "dni": 810.0, "dhi": 95.0, "clouds": 12, "temp": 18.5}, _FAILED)

    await coordinator.async_force_fetch_weather()
    assert coordinator._weather["clouds"] == 12
    await coordinator.async_force_fetch_weather()

    assert coordinator._weather == {"temp": None, "clouds": None, "description": "unavailable"}
    # Stored as the excluded sentinel, the same as a failed OWM fetch.
    assert coordinator._weather_for_storage() == (0.0, 100, "unavailable")


async def test_a_failed_open_meteo_request_does_not_touch_a_configured_owm_reading(hass, coordinator):
    coordinator.data = {}
    coordinator._owm = SimpleNamespace(
        async_fetch=AsyncMock(return_value={"temp": 9.0, "clouds": 88, "description": "owm"})
    )
    coordinator._openmeteo = _open_meteo(_FAILED)

    await coordinator.async_force_fetch_weather()

    assert coordinator._weather == {"temp": 9.0, "clouds": 88, "description": "owm"}


def _missing_store(coordinator, missed: list[int]) -> SimpleNamespace:
    """A store stand-in holding ``missed`` as the slots stored without irradiance."""
    coordinator._opts = {**coordinator._opts, CONF_DB_ENABLED: True}
    return SimpleNamespace(
        async_get_slots_missing_irradiance=AsyncMock(return_value=missed),
        async_fill_weather=AsyncMock(return_value=len(missed)),
    )


async def test_slots_missed_earlier_are_filled_from_the_same_response(hass, coordinator):
    """One request serves the current slot and every recent daylight slot stored without irradiance."""
    now = 1_795_000_200
    coordinator._owm = None
    coordinator._db = _missing_store(coordinator, [now - 3600, now - 1800])
    per_epoch = {
        now: {"ghi": 500.0, "dni": 600.0, "dhi": 90.0, "clouds": 20.6, "temp": 19.0},
        now - 1800: {"ghi": 480.5, "dni": 590.0, "dhi": 88.0, "clouds": 33.5, "temp": 18.4},
        now - 3600: {"ghi": 0.0, "dni": 0.0, "dhi": 0.0, "clouds": 40.0, "temp": 18.0},  # Still dark: left.
    }
    coordinator._openmeteo = SimpleNamespace(
        async_get_intervals=AsyncMock(side_effect=lambda eps: {e: per_epoch[e] for e in eps})
    )

    await coordinator._fetch_weather_sources(now)

    coordinator._openmeteo.async_get_intervals.assert_awaited_once_with([now, now - 3600, now - 1800])
    since, before = coordinator._db.async_get_slots_missing_irradiance.await_args.args
    assert (since, before) == (now - OPENMETEO_CATCHUP_S, now)  # The current slot is written fresh, not filled.
    values, description = coordinator._db.async_fill_weather.await_args.args
    # Clouds truncated to a whole percent, as the live write stores them.
    assert values == {now - 1800: {"ghi": 480.5, "dni": 590.0, "dhi": 88.0, "clouds": 33, "temp": 18.4}}
    assert description == "open-meteo"
    assert coordinator._weather["clouds"] == 20


async def test_with_owm_configured_only_the_irradiance_is_filled(hass, coordinator):
    """OWM supplied those slots' clouds/temp; the late Open-Meteo response is not theirs to replace."""
    now = 1_795_000_200
    coordinator._owm = SimpleNamespace(
        async_fetch=AsyncMock(return_value={"temp": 9.0, "clouds": 88, "description": "owm"})
    )
    coordinator._db = _missing_store(coordinator, [now - 1800])
    coordinator._openmeteo = _open_meteo({"ghi": 480.5, "dni": 590.0, "dhi": 88.0, "clouds": 33.5, "temp": 18.4})

    await coordinator._fetch_weather_sources(now)

    values, description = coordinator._db.async_fill_weather.await_args.args
    assert values == {now - 1800: {"ghi": 480.5, "dni": 590.0, "dhi": 88.0}}
    assert description is None


async def test_nothing_is_filled_while_the_request_is_still_failing(hass, coordinator):
    now = 1_795_000_200
    coordinator._owm = None
    coordinator._db = _missing_store(coordinator, [now - 1800])
    coordinator._openmeteo = _open_meteo(_FAILED)

    await coordinator._fetch_weather_sources(now)

    values, _ = coordinator._db.async_fill_weather.await_args.args
    assert values == {}


@pytest.mark.parametrize("store", ["none", "disabled"])
async def test_no_store_means_no_catch_up_query(hass, coordinator, store):
    now = 1_795_000_200
    coordinator._owm = None
    if store == "none":
        coordinator._db = None
    else:
        coordinator._db = _missing_store(coordinator, [now - 1800])
        coordinator._opts = {**coordinator._opts, CONF_DB_ENABLED: False}
    coordinator._openmeteo = _open_meteo({"ghi": 500.0, "dni": 600.0, "dhi": 90.0, "clouds": 20, "temp": 19.0})

    await coordinator._fetch_weather_sources(now)

    coordinator._openmeteo.async_get_intervals.assert_awaited_once_with([now])


async def test_async_force_fetch_weather_raises_when_no_source_is_enabled(hass, coordinator):
    """Nothing to fetch is reported, not silently treated as success."""
    coordinator.data = {}
    coordinator._owm = None
    coordinator._openmeteo = None

    with pytest.raises(ServiceValidationError):
        await coordinator.async_force_fetch_weather()


# ---------------------------------------------------------------------------
# misc static helpers
# ---------------------------------------------------------------------------

def test_snap_to_half_hour():
    assert SolcastEnhancedCoordinator._snap_to_half_hour(1800 + 901) == 1800 * 2
    assert SolcastEnhancedCoordinator._snap_to_half_hour(1800 + 899) == 1800


# ---------------------------------------------------------------------------
# _do_update — end-to-end orchestration (read → persist → return)
# ---------------------------------------------------------------------------

class _FakeStore:
    """Minimal SqliteStore stand-in capturing inserted rows."""

    def __init__(self):
        self.records: list[dict] = []
        self.prune_calls = 0

    async def async_insert_record(self, rec):
        self.records.append(rec)

    async def async_get_record_count(self):
        return len(self.records)

    async def async_get_sites(self):
        return sorted({r["site"] for r in self.records})

    async def async_prune(self, days):
        self.prune_calls += 1
        return 0

    async def async_get_records_for_shading(self, site=None, **kwargs):
        # The shading advisory runs unconditionally (it is read-only and never
        # reaches the push), so every orchestration test hits this.
        return []


_ORCH_CONFIG = {
    CONF_LATITUDE: -37.9,
    CONF_LONGITUDE: 145.0,
    CONF_CAPACITY_KW: 5.0,
    CONF_TILT: 20.0,
    CONF_AZIMUTH: 0.0,
    CONF_PV_ACTUAL_SENSOR: "sensor.pv_power_30min",
    CONF_PV_EXPORT_SENSOR: "sensor.pv_export_30min",
    CONF_AUTO_TUNING: False,
    CONF_AUTO_DAMPENING: False,
}


def _orch_coordinator(hass, options=None):
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=_ORCH_CONFIG,
        options=options or {},
        entry_id="orch",
        title="orch",
    )
    entry.add_to_hass(hass)
    return SolcastEnhancedCoordinator(hass, entry)


def _set_pv(hass, actual="3.5", export="1.2"):
    hass.states.async_set("sensor.pv_power_30min", actual, {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.pv_export_30min", export, {"unit_of_measurement": "kW"})


async def test_do_update_persists_total_row_and_returns(hass, mock_base_coordinator):
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True})
    coord._db = _FakeStore()
    _set_pv(hass)

    result = await coord._do_update()

    # Return payload reflects the reads.
    assert result["pv_actual"] == pytest.approx(3.5)
    assert result["pv_export"] == pytest.approx(1.2)
    assert result["forecast_now"] == pytest.approx(2.5)   # from base coordinator
    assert result["forecast_today"] == pytest.approx(18.0)
    assert result["base_status"] == "connected"
    assert result["db_records"] == 1
    assert result["dc_telemetry"] is None                 # no DC sensors configured

    # Exactly one aggregate '_total' row was written, carrying the base estimate.
    assert len(coord._db.records) == 1
    row = coord._db.records[0]
    assert row["site"] == DEFAULT_SITE_ID
    assert row["pv_actual"] == pytest.approx(3.5)
    assert row["pv_estimate"] == pytest.approx(3.0)       # base pv_estimate (no detailedForecast)
    assert coord._db_sites == [DEFAULT_SITE_ID]


async def test_do_update_no_base_no_db(hass):
    # No base integration in hass.data, DB disabled → no writes, status reflects it.
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: False})
    _set_pv(hass, actual="2.0", export="0.0")

    result = await coord._do_update()

    assert result["base_status"] == "not_detected"
    assert result["pv_actual"] == pytest.approx(2.0)
    assert result["forecast_now"] == 0.0                  # fallback, no forecast sensor
    assert result["db_records"] == 0


async def test_do_update_fires_tuning_and_dampening_timers(hass, mock_base_coordinator):
    # Auto tuning + dampening on with zeroed last-run timestamps → both fire.
    coord = _orch_coordinator(hass, {
        CONF_DB_ENABLED: False,
        CONF_AUTO_TUNING: True,
        CONF_AUTO_DAMPENING: True,
    })
    _set_pv(hass)

    with patch.object(coord, "_run_tuning", new=AsyncMock()) as tune, \
         patch.object(coord, "_run_dampening", new=AsyncMock()) as damp:
        await coord._do_update()
        tune.assert_awaited_once()
        damp.assert_awaited_once()

    assert coord._last_tuning_ts > 0
    assert coord._last_dampening_ts > 0


async def test_do_update_prefers_detailed_forecast_slot(hass, mock_base_coordinator):
    # A detailedForecast slot for the current period overrides the base estimate.
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True})
    coord._db = _FakeStore()
    _set_pv(hass)

    # The DB forecast lookup keys off period_epoch − 1800; replicate the snap so
    # the entry lands exactly on the slot the update will query.
    slot_start = coord._snap_to_half_hour(int(time.time())) - 1800
    start_dt = datetime.fromtimestamp(slot_start, tz=timezone.utc)
    hass.states.async_set(FORECAST_SENSOR, "20.0", {
        "detailedForecast": [
            {"period_start": start_dt, "pv_estimate": 6.6,
             "pv_estimate10": 5.0, "pv_estimate90": 7.0},
        ],
    })

    await coord._do_update()
    row = coord._db.records[0]
    assert row["pv_estimate"] == pytest.approx(6.6)       # detailedForecast wins over base 3.0
    assert row["pv_estimate90"] == pytest.approx(7.0)


# ---------------------------------------------------------------------------
# _read_site_actuals — multi-site measurement
# ---------------------------------------------------------------------------

async def test_read_site_actuals_single_site_group(hass, coordinator):
    hass.states.async_set("sensor.inv_ac", "4.0", {"unit_of_measurement": "kW"})
    opts = {CONF_SITE_GROUPS: [{"ac_sensor": "sensor.inv_ac", "site": "r1"}]}
    out = coordinator._read_site_actuals(opts, 1000)
    assert out["r1"][0] == pytest.approx(4.0)


async def test_read_site_actuals_dc_apportionment(hass, coordinator):
    # AC split across two strings by their DC share (3:1 → 0.75 / 0.25).
    hass.states.async_set("sensor.inv_ac", "5.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.mppt1", "3.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.mppt2", "1.0", {"unit_of_measurement": "kW"})
    opts = {CONF_SITE_GROUPS: [{
        "ac_sensor": "sensor.inv_ac",
        "strings": [
            {"site": "r1", "dc_sensor": "sensor.mppt1"},
            {"site": "r2", "dc_sensor": "sensor.mppt2"},
        ],
    }]}
    out = coordinator._read_site_actuals(opts, 1000)
    assert out["r1"][0] == pytest.approx(5.0 * 0.75)
    assert out["r2"][0] == pytest.approx(5.0 * 0.25)


async def test_read_site_actuals_dc_apportionment_multi_sensor(hass, coordinator):
    """An array whose DC arrives on several MPPTs sums them before taking the share.

    Deliberately lopsided (2 + 1 vs 1) so an implementation that read only the first
    sensor of the list would produce a different, wrong split.
    """
    hass.states.async_set("sensor.inv_ac", "8.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.mppt1", "2.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.mppt2", "1.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.mppt3", "1.0", {"unit_of_measurement": "kW"})
    opts = {CONF_SITE_GROUPS: [{
        "ac_sensor": "sensor.inv_ac",
        "strings": [
            {"site": "r1", "dc_sensors": ["sensor.mppt1", "sensor.mppt2"]},
            {"site": "r2", "dc_sensors": ["sensor.mppt3"]},
        ],
    }]}
    out = coordinator._read_site_actuals(opts, 1000)
    assert out["r1"][0] == pytest.approx(8.0 * 0.75)
    assert out["r2"][0] == pytest.approx(8.0 * 0.25)


async def test_read_site_actuals_dc_sensors_supersedes_legacy_key(hass, coordinator):
    """``dc_sensors`` wins when a legacy ``dc_sensor`` is also present on the string."""
    hass.states.async_set("sensor.inv_ac", "4.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.new", "3.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.old", "1.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.other", "1.0", {"unit_of_measurement": "kW"})
    opts = {CONF_SITE_GROUPS: [{
        "ac_sensor": "sensor.inv_ac",
        "strings": [
            {"site": "r1", "dc_sensors": ["sensor.new"], "dc_sensor": "sensor.old"},
            {"site": "r2", "dc_sensors": ["sensor.other"]},
        ],
    }]}
    out = coordinator._read_site_actuals(opts, 1000)
    assert out["r1"][0] == pytest.approx(4.0 * 0.75)


async def test_read_site_actuals_zero_dc_yields_zero(hass, coordinator):
    # Σ dc == 0 → guarded, each string gets 0 (no divide-by-zero).
    hass.states.async_set("sensor.inv_ac", "5.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.mppt1", "0", {"unit_of_measurement": "kW"})
    opts = {CONF_SITE_GROUPS: [{
        "ac_sensor": "sensor.inv_ac",
        "strings": [{"site": "r1", "dc_sensor": "sensor.mppt1"}],
    }]}
    assert coordinator._read_site_actuals(opts, 1000)["r1"][0] == 0.0


async def test_read_site_actuals_no_groups(coordinator):
    assert coordinator._read_site_actuals({}, 1000) == {}


async def test_read_site_actuals_skips_group_without_ac(hass, coordinator):
    opts = {CONF_SITE_GROUPS: [{"site": "r1"}]}  # no ac_sensor
    assert coordinator._read_site_actuals(opts, 1000) == {}


# ---------------------------------------------------------------------------
# _do_update — per-site rows
# ---------------------------------------------------------------------------

async def test_do_update_writes_per_site_rows(hass, mock_base_coordinator):
    rid = "abcd-1234"
    groups = [{"ac_sensor": "sensor.inv_ac", "site": rid}]
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True, CONF_SITE_GROUPS: groups})
    coord._db = _FakeStore()
    _set_pv(hass)
    hass.states.async_set("sensor.inv_ac", "4.0", {"unit_of_measurement": "kW"})

    slot_start = coord._snap_to_half_hour(int(time.time())) - 1800
    start_dt = datetime.fromtimestamp(slot_start, tz=timezone.utc)
    hass.states.async_set(FORECAST_SENSOR, "20.0", {
        f"detailedForecast-{rid}": [{"period_start": start_dt, "pv_estimate": 2.2}],
    })

    await coord._do_update()

    rows = {r["site"]: r for r in coord._db.records}
    assert set(rows) == {DEFAULT_SITE_ID, rid}
    # Per-site row carries the apportioned actual, its own forecast, and no battery.
    assert rows[rid]["pv_actual"] == pytest.approx(4.0)
    assert rows[rid]["pv_estimate"] == pytest.approx(2.2)
    assert rows[rid]["battery_charge"] == 0.0
    assert set(coord._db_sites) == {DEFAULT_SITE_ID, rid}


async def test_do_update_stores_the_export_peak_on_every_row(hass, mock_base_coordinator):
    """End-to-end: the export meter's interval peak is captured alongside its mean
    and replicated onto the per-site rows, exactly as ``pv_export`` already is.

    The mean (1.2 kW) and the peak (4.9 kW) are deliberately far apart — the whole
    of issue #86 is that a partly-capped slot averages down to something the export
    gate reads as uncapped.
    """
    rid = "abcd-1234"
    groups = [{"ac_sensor": "sensor.inv_ac", "site": rid}]
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True, CONF_SITE_GROUPS: groups})
    coord._db = _FakeStore()
    _set_pv(hass)
    hass.states.async_set("sensor.inv_ac", "4.0", {"unit_of_measurement": "kW"})

    async def _samples(entity_ids, start, end):
        assert "sensor.pv_export_30min" in entity_ids  # the meter rides the DC batch
        return {"sensor.pv_export_30min": [(float(start), 0.4), (float(end), 4.9)]}

    with patch.object(coord, "_interval_samples", side_effect=_samples):
        await coord._do_update()

    rows = {r["site"]: r for r in coord._db.records}
    assert set(rows) == {DEFAULT_SITE_ID, rid}
    for row in rows.values():
        assert row["pv_export"] == pytest.approx(1.2)      # the mean, unchanged
        assert row["pv_export_max"] == pytest.approx(4.9)  # the peak, new


async def test_do_update_export_peak_is_zero_without_recorder_history(hass, mock_base_coordinator):
    """No recorder history (or no export sensor) leaves the 0.0 sentinel, which both
    consumers read as "unknown" and fall back to the mean-only behaviour."""
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True})
    coord._db = _FakeStore()
    _set_pv(hass)

    await coord._do_update()

    assert coord._db.records[0]["pv_export_max"] == 0.0


async def test_do_update_total_summed_from_sites_when_no_system_sensor(hass, mock_base_coordinator):
    """No whole-system generation sensor → the '_total' row sums the per-site reads.

    A pure-microinverter setup maps only per-array sensors; the aggregate that
    drives tuning/dampening must still be populated rather than left at zero.
    """
    config = {k: v for k, v in _ORCH_CONFIG.items() if k != CONF_PV_ACTUAL_SENSOR}
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=config,
        options={
            CONF_DB_ENABLED: True,
            CONF_SITE_GROUPS: [
                {"ac_sensor": "sensor.ac_a", "site": "AAAA"},
                {"ac_sensor": "sensor.ac_b", "site": "BBBB"},
            ],
        },
        entry_id="orch_sum",
        title="orch",
    )
    entry.add_to_hass(hass)
    coord = SolcastEnhancedCoordinator(hass, entry)
    coord._db = _FakeStore()
    hass.states.async_set("sensor.ac_a", "2.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.ac_b", "1.5", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.pv_export_30min", "0.0", {"unit_of_measurement": "kW"})

    result = await coord._do_update()

    assert result["pv_actual"] == pytest.approx(3.5)
    total_row = next(r for r in coord._db.records if r["site"] == DEFAULT_SITE_ID)
    assert total_row["pv_actual"] == pytest.approx(3.5)


async def test_do_update_system_sensor_takes_precedence_over_site_sum(hass, mock_base_coordinator):
    """A configured whole-system sensor wins; the per-site sum never overrides it."""
    coord = _orch_coordinator(
        hass,
        {
            CONF_DB_ENABLED: True,
            CONF_SITE_GROUPS: [
                {"ac_sensor": "sensor.ac_a", "site": "AAAA"},
                {"ac_sensor": "sensor.ac_b", "site": "BBBB"},
            ],
        },
    )
    coord._db = _FakeStore()
    _set_pv(hass, actual="3.5", export="0.0")  # system sensor reads 3.5
    hass.states.async_set("sensor.ac_a", "2.0", {"unit_of_measurement": "kW"})
    hass.states.async_set("sensor.ac_b", "10.0", {"unit_of_measurement": "kW"})  # sum 12, ignored

    result = await coord._do_update()

    assert result["pv_actual"] == pytest.approx(3.5)


def test_sum_site_actuals_picks_earliest_start():
    """Energy-counter site reads carry a start epoch → the total takes the earliest."""
    out = SolcastEnhancedCoordinator._sum_site_actuals(
        {"A": (2.0, 1_000_900), "B": (1.5, 1_000_000), "C": (0.5, None)}
    )
    assert out[0] == pytest.approx(4.0)
    assert out[1] == 1_000_000  # min of the non-None starts


def test_sum_site_actuals_all_power_mode_no_start():
    """Averaged-power site reads carry no start → start stays None."""
    assert SolcastEnhancedCoordinator._sum_site_actuals({"A": (2.0, None), "B": (1.5, None)}) == (
        pytest.approx(3.5),
        None,
    )


def test_sum_site_actuals_empty():
    """Degenerate: no site reads → zero total, no start (no crash)."""
    assert SolcastEnhancedCoordinator._sum_site_actuals({}) == (0.0, None)


async def test_do_update_no_system_sensor_no_sites_total_stays_zero(hass, mock_base_coordinator):
    """No system sensor and no per-site groups → '_total' pv_actual is 0, no error."""
    config = {k: v for k, v in _ORCH_CONFIG.items() if k != CONF_PV_ACTUAL_SENSOR}
    entry = MockConfigEntry(
        domain=DOMAIN, data=config, options={CONF_DB_ENABLED: True}, entry_id="orch_zero", title="orch"
    )
    entry.add_to_hass(hass)
    coord = SolcastEnhancedCoordinator(hass, entry)
    coord._db = _FakeStore()
    hass.states.async_set("sensor.pv_export_30min", "0.0", {"unit_of_measurement": "kW"})

    result = await coord._do_update()

    assert result["pv_actual"] == 0.0
    total_row = next(r for r in coord._db.records if r["site"] == DEFAULT_SITE_ID)
    assert total_row["pv_actual"] == 0.0


# ---------------------------------------------------------------------------
# _run_tuning / _run_site_tuning
# ---------------------------------------------------------------------------

class _TuningStore(_FakeStore):
    """Fake store that also serves tuning queries per site."""

    def __init__(self, records_by_site):
        super().__init__()
        self._by_site = records_by_site
        self.tuning_gates: list[tuple[str, dict]] = []

    async def async_get_records_for_tuning(self, site, **kwargs):
        # Accepts either gate: cloud_max (OWM) or kt_threshold (clearness index).
        # Recorded, not just swallowed — which gate the coordinator asks for is the
        # whole point of the Kt work, and a fake that ignores kwargs would pass
        # just as happily if tuning silently reverted to the cloud gate.
        self.tuning_gates.append((site, kwargs))
        return self._by_site.get(site, [])


async def test_run_tuning_no_db_noop(hass, coordinator):
    coordinator._db = None
    await coordinator._run_tuning({**coordinator._entry.data})
    assert coordinator._tuning_result is None


async def test_run_tuning_no_records_skips(hass, coordinator):
    coordinator._db = _TuningStore({})  # no rows for any site
    await coordinator._run_tuning({**coordinator._entry.data})
    assert coordinator._tuning_result is None


async def test_run_tuning_sets_aggregate_and_per_site(hass):
    rid = "abcd-1234"
    groups = [{"ac_sensor": "sensor.inv_ac", "site": rid}]
    coord = _orch_coordinator(hass, {CONF_SITE_GROUPS: groups})
    coord._sites = [
        {"resource_id": rid, "name": "Home", "capacity": 8, "tilt": 24.75, "azimuth": 7},
    ]
    recs = [{"row": 1}]
    coord._db = _TuningStore({DEFAULT_SITE_ID: recs, rid: recs})

    fake = MagicMock(return_value={
        "tilt": 22.0, "azimuth": -10.0, "rmse_kw": 0.3, "n_records": 40,
    })
    opts = {**coord._entry.data, **coord._entry.options}
    with patch("custom_components.solcast_solar_enhanced.coordinator.run_tuning", fake):
        await coord._run_tuning(opts)

    assert coord._tuning_result["tilt"] == 22.0
    assert rid in coord._site_tuning_results
    assert coord._site_tuning_results[rid]["name"] == "Home"
    assert coord._site_tuning_results[rid]["resource_id"] == rid


async def test_tuning_uses_kt_gate_by_default_aggregate_and_per_site(hass):
    """Tuning selects its clear-sky rows by the measured Kt, not the model cloud %.

    Open-Meteo is on by default, so both the aggregate `_total` query and every
    per-site query must carry the clearness-index gate — and must NOT also carry
    `cloud_max`, whose 20% ceiling would be applied to the sentinel 100 the cloud
    column holds when OWM is absent.
    """
    rid = "abcd-1234"
    coord = _orch_coordinator(hass, {CONF_SITE_GROUPS: [{"ac_sensor": "sensor.inv_ac", "site": rid}]})
    coord._sites = [{"resource_id": rid, "name": "Home", "capacity": 8, "tilt": 24.75, "azimuth": 7}]
    recs = [{"row": 1}]
    coord._db = _TuningStore({DEFAULT_SITE_ID: recs, rid: recs})

    opts = {**coord._entry.data, **coord._entry.options}
    with patch("custom_components.solcast_solar_enhanced.coordinator.run_tuning", MagicMock(return_value=None)):
        await coord._run_tuning(opts)

    assert [site for site, _ in coord._db.tuning_gates] == [DEFAULT_SITE_ID, rid]
    for site, kwargs in coord._db.tuning_gates:
        assert kwargs["kt_threshold"] == DEFAULT_KT_THRESHOLD, site
        assert kwargs["kt_zenith_max"] == KT_ZENITH_MAX
        assert kwargs["kt_ghi_cs_floor"] == KT_GHI_CS_FLOOR
        assert "cloud_max" not in kwargs, site


async def test_tuning_falls_back_to_cloud_gate_without_openmeteo(hass):
    """With Open-Meteo off there is no measured GHI, so the OWM cloud gate is all there is."""
    coord = _orch_coordinator(hass, {CONF_OPENMETEO_ENABLED: False})
    coord._db = _TuningStore({DEFAULT_SITE_ID: [{"row": 1}]})

    opts = {**coord._entry.data, **coord._entry.options}
    with patch("custom_components.solcast_solar_enhanced.coordinator.run_tuning", MagicMock(return_value=None)):
        await coord._run_tuning(opts)

    _, kwargs = coord._db.tuning_gates[0]
    assert kwargs == {"cloud_max": DEFAULT_CLOUD_THRESHOLD}


async def test_tuning_disables_in_tuning_cloud_refilter_under_kt_gate(hass):
    """The SQL Kt gate already picked the rows; run_tuning's own cloud filter must not re-drop them.

    `clouds` is the 100% sentinel when OWM is absent, so any threshold ≤ 100 would
    discard every Kt-selected row inside run_tuning. Above 100 disables it.
    """
    coord = _orch_coordinator(hass)
    opts = {**coord._entry.data, **coord._entry.options}
    assert coord._tuning_cloud_threshold(opts) > 100
    assert coord._tuning_cloud_threshold({**opts, CONF_OPENMETEO_ENABLED: False}) == DEFAULT_CLOUD_THRESHOLD


async def test_run_site_tuning_no_site_ids_noop(hass, coordinator):
    coordinator._db = _TuningStore({DEFAULT_SITE_ID: [{"row": 1}]})
    await coordinator._run_site_tuning({}, export_limit=5.0)  # no CONF_SITE_GROUPS
    assert coordinator._site_tuning_results == {}


# ---------------------------------------------------------------------------
# _run_dampening — multi-site push + convergence gate
# ---------------------------------------------------------------------------

async def test_run_dampening_pushes_per_site(hass):
    # Configured site → a per-site push; the conflicting global push is skipped.
    rid = "abcd-1234"
    coord = _orch_coordinator(hass, {
        CONF_SITE_GROUPS: [{"ac_sensor": "sensor.inv_ac", "site": rid}],
        CONF_DAMPENING_GATE: False,
    })
    coord._db = _FakeStore()
    slots = [{"factor": 0.9} for _ in range(48)]
    pushed: list = []

    async def fake_compute(opts, now, lat, lon, site):
        return slots

    async def fake_push(hourly, site=None):
        pushed.append(site)

    with patch.object(coord, "_compute_dampening_slots", side_effect=fake_compute), \
         patch.object(coord, "_push_dampening", side_effect=fake_push):
        opts = {**coord._entry.data, **coord._entry.options}
        await coord._run_dampening(opts, 1000, -37.9, 145.0)

    assert pushed == [rid]
    assert coord._orientation_advisory is False


async def test_run_dampening_warns_but_still_pushes_diverged_site(hass):
    # A confident tuned orientation that diverges from the configured site raises the
    # advisory but must NOT neutralise that site's curve (advisory-only as of
    # 1.10.0b8 -- the tuned tilt is too weakly identified to justify suppressing a
    # measured shading curve).
    rid = "abcd-1234"
    coord = _orch_coordinator(hass, {
        CONF_SITE_GROUPS: [{"ac_sensor": "sensor.inv_ac", "site": rid}],
        CONF_DAMPENING_GATE: True,
    })
    coord._db = _FakeStore()
    coord._sites = [{"resource_id": rid, "tilt": 20.0, "azimuth": 0.0}]
    coord._site_tuning_results = {
        rid: {"tilt": 55.0, "azimuth": 80.0, "n_records": DAMPENING_GATE_MIN_RECORDS + 10},
    }
    slots = [{"factor": 0.8} for _ in range(48)]
    pushed: dict = {}

    async def fake_compute(opts, now, lat, lon, site):
        return slots

    async def fake_push(hourly, site=None):
        pushed[site] = hourly

    with patch.object(coord, "_compute_dampening_slots", side_effect=fake_compute), \
         patch.object(coord, "_push_dampening", side_effect=fake_push):
        opts = {**coord._entry.data, **coord._entry.options}
        await coord._run_dampening(opts, 1000, -37.9, 145.0)

    assert coord._orientation_advisory is True
    assert pushed[rid] and all(f == pytest.approx(0.8) for f in pushed[rid])


# ---------------------------------------------------------------------------
# _interval_values — recorder-backed DC history
# ---------------------------------------------------------------------------

async def test_interval_values_empty_ids(coordinator):
    assert await coordinator._interval_values(set(), 1000, 2000) == {}


async def test_interval_values_reads_recorder(hass, coordinator):
    states = {"sensor.v1": [
        SimpleNamespace(state="414.0"),
        SimpleNamespace(state="unknown"),  # non-numeric → skipped
        SimpleNamespace(state="410.5"),
    ]}
    rec = MagicMock()
    rec.async_add_executor_job = AsyncMock(side_effect=lambda f, *a: f(*a))
    with patch("homeassistant.components.recorder.get_instance", return_value=rec), \
         patch("homeassistant.components.recorder.history.get_significant_states",
               return_value=states):
        out = await coordinator._interval_values({"sensor.v1"}, 1000, 2000)
    assert out == {"sensor.v1": [414.0, 410.5]}


async def test_interval_values_recorder_error_degrades(hass, coordinator):
    rec = MagicMock()
    rec.async_add_executor_job = AsyncMock(side_effect=RuntimeError("recorder down"))
    with patch("homeassistant.components.recorder.get_instance", return_value=rec), \
         patch("homeassistant.components.recorder.history.get_significant_states",
               return_value={}):
        assert await coordinator._interval_values({"sensor.v1"}, 1000, 2000) == {}


# ---------------------------------------------------------------------------
# _do_update — history retention prune
# ---------------------------------------------------------------------------

async def test_do_update_prunes_history(hass, mock_base_coordinator):
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True, CONF_DB_RETENTION_DAYS: 7})
    store = _FakeStore()
    store.async_prune = AsyncMock(return_value=3)  # report 3 rows removed
    coord._db = store
    _set_pv(hass)

    await coord._do_update()

    store.async_prune.assert_awaited_once_with(7)
    assert coord._last_prune_ts > 0


async def test_do_update_no_prune_when_retention_zero(hass, mock_base_coordinator):
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True, CONF_DB_RETENTION_DAYS: 0})
    store = _FakeStore()
    store.async_prune = AsyncMock(return_value=0)
    coord._db = store
    _set_pv(hass)

    await coord._do_update()

    store.async_prune.assert_not_awaited()
    assert coord._last_prune_ts == 0.0


async def test_run_site_tuning_skips_site_without_records(hass):
    # Two configured sites; only r1 has rows → r2 hits the `continue` and is absent.
    coord = _orch_coordinator(hass, {CONF_SITE_GROUPS: [
        {"ac_sensor": "sensor.a", "site": "r1"},
        {"ac_sensor": "sensor.b", "site": "r2"},
    ]})
    coord._sites = [{"resource_id": "r1", "name": "A"}]
    coord._db = _TuningStore({"r1": [{"row": 1}]})  # r2 absent

    fake = MagicMock(return_value={"tilt": 20.0, "azimuth": 0.0, "rmse_kw": 0.1, "n_records": 10})
    opts = {**coord._entry.data, **coord._entry.options}
    with patch("custom_components.solcast_solar_enhanced.coordinator.run_tuning", fake):
        await coord._run_site_tuning(opts, export_limit=5.0)

    assert "r1" in coord._site_tuning_results
    assert "r2" not in coord._site_tuning_results


# ---------------------------------------------------------------------------
# _fetch_undampened_estimate — the pre-dampening denominator (issue #50)
# ---------------------------------------------------------------------------

SLOT = 1717200000  # A clean half-hour boundary.


def _register_query(hass, handler):
    """Register a stand-in for the base's query_forecast_data action."""
    hass.services.async_register(
        BASE_DOMAIN, "query_forecast_data", handler, supports_response="only"
    )


async def test_fetch_undampened_returns_matching_slot(hass, coordinator):
    captured = {}

    async def handler(call):
        captured.update(call.data)
        return {"data": [{"period_start": datetime.fromtimestamp(SLOT, tz=timezone.utc),
                          "pv_estimate": 6.5}]}

    _register_query(hass, handler)
    assert await coordinator._fetch_undampened_estimate(DEFAULT_SITE_ID, SLOT) == 6.5
    # The property total is addressed as 'all': the action maps underscores to
    # hyphens, so '_total' would arrive as a bogus '-total'.
    assert captured["site"] == "all"
    assert captured["undampened"] is True


async def test_fetch_undampened_passes_site_resource_id(hass, coordinator):
    captured = {}

    async def handler(call):
        captured.update(call.data)
        return {"data": [{"period_start": datetime.fromtimestamp(SLOT, tz=timezone.utc),
                          "pv_estimate": 3.0}]}

    _register_query(hass, handler)
    assert await coordinator._fetch_undampened_estimate("8be0-533e-baad-4841", SLOT) == 3.0
    assert captured["site"] == "8be0-533e-baad-4841"


async def test_fetch_undampened_no_service_returns_zero(hass, coordinator):
    """An older base without the action must degrade, not raise."""
    assert await coordinator._fetch_undampened_estimate(DEFAULT_SITE_ID, SLOT) == 0.0


async def test_fetch_undampened_service_error_returns_zero(hass, coordinator):
    """The base raises when the slot falls outside its retained undampened window."""

    async def handler(call):
        raise ValueError("Range is invalid")

    _register_query(hass, handler)
    assert await coordinator._fetch_undampened_estimate(DEFAULT_SITE_ID, SLOT) == 0.0


async def test_fetch_undampened_ignores_other_slots(hass, coordinator):
    """A row for a different period must never be used as this slot's denominator."""

    async def handler(call):
        return {"data": [{"period_start": datetime.fromtimestamp(SLOT + 1800, tz=timezone.utc),
                          "pv_estimate": 9.9}]}

    _register_query(hass, handler)
    assert await coordinator._fetch_undampened_estimate(DEFAULT_SITE_ID, SLOT) == 0.0


async def test_fetch_undampened_malformed_response_returns_zero(hass, coordinator):
    """Junk payload shapes must not raise into the update loop."""

    async def handler(call):
        return {"data": ["not-a-dict", {"period_start": None, "pv_estimate": 1.0}]}

    _register_query(hass, handler)
    assert await coordinator._fetch_undampened_estimate(DEFAULT_SITE_ID, SLOT) == 0.0


async def test_fetch_undampened_empty_response_returns_zero(hass, coordinator):
    async def handler(call):
        return {"data": []}

    _register_query(hass, handler)
    assert await coordinator._fetch_undampened_estimate(DEFAULT_SITE_ID, SLOT) == 0.0


async def test_do_update_stores_undampened_estimate_on_total_row(hass, mock_base_coordinator):
    """End-to-end: a real update cycle asks the base for the pre-dampening forecast
    and persists it alongside the dampened one (issue #50)."""
    asked = []

    async def handler(call):
        asked.append(call.data["site"])
        # Answer for whatever slot the cycle actually asked about.
        return {"data": [{"period_start": call.data["start_date_time"], "pv_estimate": 7.75}]}

    _register_query(hass, handler)
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True})
    coord._db = _FakeStore()
    _set_pv(hass)

    await coord._do_update()

    row = coord._db.records[0]
    assert asked == ["all"], "the property total must be queried as 'all'"
    assert row["pv_estimate_undampened"] == pytest.approx(7.75)
    # The dampened estimate is still stored — both are kept.
    assert row["pv_estimate"] == pytest.approx(3.0)


async def test_do_update_undampened_absent_stores_zero(hass, mock_base_coordinator):
    """With no base action registered the cycle still writes, storing the 0 sentinel."""
    coord = _orch_coordinator(hass, {CONF_DB_ENABLED: True})
    coord._db = _FakeStore()
    _set_pv(hass)

    await coord._do_update()

    assert coord._db.records[0]["pv_estimate_undampened"] == 0.0


# ---------------------------------------------------------------------------
# Capacity resolution — Solcast's AC `capacity` drives the clipping ceiling
# (issue #59). Both operands of the clip comparison are AC (measured output and
# Solcast's forecast), so a DC figure puts the threshold out of reach.
# ---------------------------------------------------------------------------

# Deliberately asymmetric: the two arrays differ from each other, both differ
# from their DC ratings, and none equals the manual option. A implementation
# that grabbed capacity_dc, the property total, or the manual value is
# distinguishable from the right one by the number alone.
_SITES = [
    {"resource_id": "site-a", "capacity": 4.0, "capacity_dc": 5.4},
    {"resource_id": "site-b", "capacity": 6.0, "capacity_dc": 7.8},
]
_MANUAL = {CONF_CAPACITY_KW: 9.9}


async def test_discovered_capacity_sums_ac_not_dc(hass, coordinator):
    coordinator._sites = list(_SITES)
    # 4 + 6, not 5.4 + 7.8 — capacity_dc is the module rating and would sit above
    # anything the inverters can emit.
    assert coordinator._discovered_capacity() == pytest.approx(10.0)


async def test_discovered_capacity_per_site(hass, coordinator):
    coordinator._sites = list(_SITES)
    assert coordinator._discovered_capacity(_SITES[1]) == pytest.approx(6.0)


async def test_discovered_capacity_none_when_absent(hass, coordinator):
    coordinator._sites = [{"resource_id": "site-a", "capacity": 0.0}]
    assert coordinator._discovered_capacity() is None
    assert coordinator._discovered_capacity({"resource_id": "x"}) is None


async def test_capacity_kw_prefers_discovery(hass, coordinator):
    coordinator._sites = list(_SITES)
    assert coordinator._capacity_kw(_MANUAL) == pytest.approx(10.0)
    assert coordinator._capacity_kw(_MANUAL, _SITES[0]) == pytest.approx(4.0)


async def test_capacity_kw_falls_back_to_manual_option(hass, coordinator):
    coordinator._sites = []
    assert coordinator._capacity_kw(_MANUAL) == pytest.approx(9.9)
    assert coordinator._capacity_kw({}) == pytest.approx(DEFAULT_CAPACITY_KW)


async def test_dampening_slots_clip_at_the_targets_own_capacity(hass, coordinator):
    """A per-site curve must be clipped at that array's rating, not the property total.

    Passing the property-wide sum sets the ceiling at roughly every array added
    together, which no single array can reach — so the clipping filter is dead for
    per-site dampening even on a system with no DC oversizing at all.
    """
    coordinator._sites = list(_SITES)
    seen: list[float] = []

    def _capture(**kwargs):
        seen.append(kwargs["capacity_kw"])
        return {
            "factor": 1.0, "alpha": 0.0, "source": "no_data", "clear_sky_basis": "kt",
            "quality_records": 0.0, "avg_quality": 0.0, "clipped_excluded": 0,
            "forecast_clipped": 0, "undampened_records": 0,
        }

    # Midday midsummer in Melbourne so the grid has daytime slots to compute.
    noon = int(datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc).timestamp())
    with patch(
        "custom_components.solcast_solar_enhanced.coordinator.compute_dampening",
        side_effect=_capture,
    ):
        await coordinator._compute_dampening_slots(_MANUAL, noon, -37.9, 145.04, "site-a")
        per_site = sorted(set(seen))
        seen.clear()
        await coordinator._compute_dampening_slots(_MANUAL, noon, -37.9, 145.04, DEFAULT_SITE_ID)
        property_wide = sorted(set(seen))

    assert per_site == [pytest.approx(4.0)], "site-a must clip at its own 4 kW"
    assert property_wide == [pytest.approx(10.0)], "the _total curve clips at the sum"


# ---------------------------------------------------------------------------
# _check_capacity_is_ac — the repair issue for a stored DC figure (issue #59)
# ---------------------------------------------------------------------------

def _issue(hass):
    return ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_CAPACITY_LOOKS_DC)


async def test_capacity_issue_raised_when_stored_value_looks_dc(hass, coordinator):
    coordinator._sites = list(_SITES)  # 10.0 kW AC discovered
    coordinator._check_capacity_is_ac({CONF_CAPACITY_KW: 13.2})  # a 1.32 DC/AC ratio
    issue = _issue(hass)
    assert issue is not None
    # The numbers must reach the user — "check your capacity" without them is
    # unactionable, since the whole point is that the two disagree.
    assert issue.translation_placeholders == {"configured": "13.20", "discovered": "10.00"}


async def test_capacity_issue_not_raised_when_value_matches_ac(hass, coordinator):
    coordinator._sites = list(_SITES)
    coordinator._check_capacity_is_ac({CONF_CAPACITY_KW: 10.0})
    assert _issue(hass) is None


async def test_capacity_issue_tolerates_rounding(hass, coordinator):
    """A slightly-high value is rounding or a genuinely oversized inverter, not DC."""
    coordinator._sites = list(_SITES)
    coordinator._check_capacity_is_ac({CONF_CAPACITY_KW: 10.4})  # within the 1.05 band
    assert _issue(hass) is None


async def test_capacity_issue_cleared_once_corrected(hass, coordinator):
    coordinator._sites = list(_SITES)
    coordinator._check_capacity_is_ac({CONF_CAPACITY_KW: 13.2})
    assert _issue(hass) is not None
    coordinator._check_capacity_is_ac({CONF_CAPACITY_KW: 10.0})
    assert _issue(hass) is None


async def test_capacity_issue_needs_discovery_evidence(hass, coordinator):
    """Without a discovered AC rating there is nothing to compare against.

    Guessing from the bare number would fire on every legitimately large system,
    so stay silent rather than cry wolf.
    """
    coordinator._sites = []
    coordinator._check_capacity_is_ac({CONF_CAPACITY_KW: 13.2})
    assert _issue(hass) is None


async def test_capacity_issue_survives_unparseable_option(hass, coordinator):
    coordinator._sites = list(_SITES)
    coordinator._check_capacity_is_ac({CONF_CAPACITY_KW: "not a number"})
    assert _issue(hass) is None
