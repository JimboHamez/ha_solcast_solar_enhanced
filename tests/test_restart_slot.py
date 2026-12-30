"""A restart mid-slot, and a counter swapped for another, must not corrupt a slot."""
from __future__ import annotations

import sqlite3
import time

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.solcast_solar_enhanced.const import (
    CONF_AUTO_DAMPENING,
    CONF_AUTO_TUNING,
    CONF_DB_ENABLED,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_OPENMETEO_ENABLED,
    CONF_PV_ACTUAL_SENSOR,
    CONF_SITE_GROUPS,
    DEFAULT_DB_FILENAME,
    DOMAIN,
)
from custom_components.solcast_solar_enhanced.coordinator import SolcastEnhancedCoordinator

BOUNDARY = 1_768_010_400  # 2026-01-10 02:00 UTC: early afternoon in Melbourne.
MIN = 60
COUNTER = "sensor.pv_counter"
OTHER = "sensor.other_counter"
KWH = {"unit_of_measurement": "kWh", "state_class": "total_increasing"}


def _at(monkeypatch, epoch: int) -> None:
    monkeypatch.setattr(time, "time", lambda: float(epoch))


def _set(hass, value: float, entity: str = COUNTER) -> None:
    hass.states.async_set(entity, str(value), KWH)


@pytest.fixture
def entry(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id="restart",
        data={
            CONF_LATITUDE: -37.9,
            CONF_LONGITUDE: 145.0,
            CONF_PV_ACTUAL_SENSOR: COUNTER,
            CONF_SITE_GROUPS: [{"ac_sensor": COUNTER, "site": "r1"}],
            CONF_DB_ENABLED: True,
            CONF_OPENMETEO_ENABLED: False,
            CONF_AUTO_TUNING: False,
            CONF_AUTO_DAMPENING: False,
        },
    )
    entry.add_to_hass(hass)
    return entry


async def _start(hass, entry) -> SolcastEnhancedCoordinator:
    """Start a coordinator the way a restart does: baselines come from disk."""
    coord = SolcastEnhancedCoordinator(hass, entry)
    await coord.async_setup()
    await coord._do_update()
    return coord


def _rows(tmp_path) -> dict[tuple[int, str], float]:
    with sqlite3.connect(tmp_path / DEFAULT_DB_FILENAME) as conn:
        rows = conn.execute("SELECT period_end_epoch, site, pv_actual FROM slot_rows")
        return {(epoch, site): kw for epoch, site, kw in rows}


# 16 min: the boundary is under 15 min away, so a moved baseline would be rejected and
# store 0. 1 and 14 min: snapped back to a finished slot, but a moved baseline would
# still cut the next reading short.
@pytest.mark.parametrize("minute", [1, 14, 16, 20, 29])
async def test_a_restart_mid_slot_still_stores_the_whole_slot(hass, entry, tmp_path, monkeypatch, minute):
    _at(monkeypatch, BOUNDARY + 30)
    _set(hass, 100.0)
    coord = await _start(hass, entry)
    await coord.async_teardown()

    # Uneven output, so a reading over part of the slot cannot match the full one.
    _at(monkeypatch, BOUNDARY + minute * MIN)
    _set(hass, 100.1)
    coord = await _start(hass, entry)
    assert (BOUNDARY + 30 * MIN, "_total") not in _rows(tmp_path)

    _at(monkeypatch, BOUNDARY + 30 * MIN + 30)
    _set(hass, 102.0)
    await coord._do_update()
    await coord.async_teardown()

    rows = _rows(tmp_path)
    assert rows[(BOUNDARY + 30 * MIN, "_total")] == pytest.approx(4.0)
    assert rows[(BOUNDARY + 30 * MIN, "r1")] == pytest.approx(4.0)


async def test_an_unfinished_slot_is_kept_out_of_the_confidence_buffers(
    hass, entry, mock_base_coordinator, monkeypatch
):
    _at(monkeypatch, BOUNDARY + 30)
    _set(hass, 100.0)
    coord = await _start(hass, entry)
    seen = len(coord._recent_bias)
    assert seen == 1  # The base's forecast is present, so a finished slot counts.
    _at(monkeypatch, BOUNDARY + 20 * MIN)
    await coord._do_update()
    assert len(coord._recent_bias) == seen
    await coord.async_teardown()


async def test_a_restart_long_after_the_last_reading_starts_again(hass, entry, monkeypatch):
    """A baseline from an earlier slot is replaced, or the next reading would span the outage."""
    _at(monkeypatch, BOUNDARY + 30)
    _set(hass, 100.0)
    await (await _start(hass, entry)).async_teardown()
    _at(monkeypatch, BOUNDARY + 100 * MIN)
    _set(hass, 105.0)
    coord = await _start(hass, entry)
    assert coord._energy_baselines["pv_actual"]["epoch"] == BOUNDARY + 100 * MIN
    await coord.async_teardown()


async def test_a_counter_reading_zero_at_startup_does_not_book_its_total(hass, entry, tmp_path, monkeypatch):
    _at(monkeypatch, BOUNDARY + 30)
    _set(hass, 100.0)
    await (await _start(hass, entry)).async_teardown()
    _at(monkeypatch, BOUNDARY + 10 * MIN)
    _set(hass, 0.0)
    coord = await _start(hass, entry)
    _at(monkeypatch, BOUNDARY + 30 * MIN + 30)
    _set(hass, 102.0)
    await coord._do_update()
    await coord.async_teardown()
    assert _rows(tmp_path)[(BOUNDARY + 30 * MIN, "_total")] == pytest.approx(4.0)


# --- Counter swap -----------------------------------------------------------


# Both directions: a lower replacement was already skipped as a counter reset, so only
# the higher one shows the spike. 20 min is a swap mid-slot, where the baseline is held.
@pytest.mark.parametrize("new_total", [41_903.0, 3.0])
@pytest.mark.parametrize("minute", [20, 30])
async def test_swapping_the_counter_starts_a_new_baseline(hass, entry, monkeypatch, new_total, minute):
    coord = SolcastEnhancedCoordinator(hass, entry)
    _set(hass, 100.0)
    _set(hass, new_total, OTHER)
    assert coord._read_pv_value(COUNTER, "auto", "pv_actual", BOUNDARY) == (0.0, None)

    swapped = BOUNDARY + minute * MIN
    assert coord._read_pv_value(OTHER, "auto", "pv_actual", swapped) == (0.0, None)
    assert coord._energy_baselines["pv_actual"] == {"value": new_total, "epoch": swapped, "entity": OTHER}

    _set(hass, new_total + 1.0, OTHER)
    kw, start = coord._read_pv_value(OTHER, "auto", "pv_actual", swapped + 30 * MIN)
    assert kw == pytest.approx(2.0)
    assert start == swapped


async def test_a_baseline_from_an_older_release_is_kept(hass, entry):
    """1.16.0 stored no entity: the upgrade must not cost a slot, and later swaps are caught."""
    coord = SolcastEnhancedCoordinator(hass, entry)
    coord._energy_baselines["pv_actual"] = {"value": 100.0, "epoch": BOUNDARY}
    _set(hass, 101.0)
    _set(hass, 41_903.0, OTHER)

    # Mid-slot the old baseline is held, but it learns its entity and is saved.
    coord._read_pv_value(COUNTER, "auto", "pv_actual", BOUNDARY + 20 * MIN)
    assert coord._energy_baselines["pv_actual"] == {"value": 100.0, "epoch": BOUNDARY, "entity": COUNTER}
    assert coord._baselines_dirty is True

    kw, _ = coord._read_pv_value(COUNTER, "auto", "pv_actual", BOUNDARY + 30 * MIN)
    assert kw == pytest.approx(2.0)
    assert coord._read_pv_value(OTHER, "auto", "pv_actual", BOUNDARY + 60 * MIN) == (0.0, None)
