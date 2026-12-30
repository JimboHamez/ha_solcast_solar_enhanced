"""Shadow mode: dampening is calculated and shown, and nothing is sent to the base."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers import issue_registry as ir

from custom_components.solcast_solar_enhanced.config_flow import _build_tuning_schema
from custom_components.solcast_solar_enhanced.const import (
    BASE_DOMAIN,
    CONF_DAMPENING_GATE,
    CONF_DAMPENING_SHADOW,
    CONF_SITE_GROUPS,
    DOMAIN,
    ISSUE_BASE_AUTO_DAMPEN,
    ISSUE_GRANULAR_CONFLICT,
)
from custom_components.solcast_solar_enhanced.coordinator import SolcastEnhancedCoordinator

NOW = 1_796_400_000
SITES = [{"resource_id": "r1"}, {"resource_id": "r2"}]
GROUPS = [{"ac_sensor": "sensor.a", "site": "r1"}, {"ac_sensor": "sensor.b", "site": "r2"}]
SLOTS = [{"factor": 0.8, "alpha": 0.9, "source": "db_history"} for _ in range(48)]


@pytest.fixture
def coordinator(hass, mock_config_entry):
    mock_config_entry.add_to_hass(hass)
    return SolcastEnhancedCoordinator(hass, mock_config_entry)


@pytest.fixture
def base_calls(hass):
    """Stand in for the base's action, recording what really goes over the wire."""
    calls: list[dict] = []

    async def handle(call):
        calls.append(dict(call.data))

    hass.services.async_register(BASE_DOMAIN, "set_dampening", handle)
    return calls


async def _run(coordinator, shadow, *, base_auto=False, granular=None, groups=None):
    opts = {CONF_DAMPENING_GATE: False, CONF_DAMPENING_SHADOW: shadow, CONF_SITE_GROUPS: groups or []}
    with (
        patch.object(coordinator, "_compute_dampening_slots", AsyncMock(return_value=SLOTS)),
        patch.object(coordinator, "_read_base_auto_dampen", return_value=base_auto),
        patch.object(coordinator, "_read_base_granular_factors", return_value=granular),
    ):
        await coordinator._run_dampening(opts, NOW, -37.9, 145.0)


def _issue(hass, key):
    return ir.async_get(hass).async_get_issue(DOMAIN, key)


@pytest.mark.parametrize(
    ("sites", "groups", "pushes"),
    [(SITES, GROUPS, 2), (SITES, None, 2), ([], None, 1)],
    ids=["per_array", "property_curve", "global_fallback"],
)
async def test_nothing_is_sent_on_any_push_path(coordinator, base_calls, sites, groups, pushes):
    coordinator._sites = sites
    await _run(coordinator, True, groups=groups)
    assert base_calls == []
    assert coordinator._dampening_pushed == set()
    # Still calculated, for the property and for each configured array.
    assert coordinator._dampening_table == SLOTS
    assert set(coordinator._site_dampening_tables) == {g["site"] for g in groups or []}

    # The same setup does push with shadow mode off, so the silence above means something.
    await _run(coordinator, False, groups=groups)
    assert len(base_calls) == pushes


async def test_it_runs_beside_the_bases_automatic_dampening(hass, coordinator, base_calls):
    """No push is blocked, so there is nothing to repair, and per-array curves still update."""
    coordinator._sites = SITES
    await _run(coordinator, False, base_auto=True, groups=GROUPS)
    assert _issue(hass, ISSUE_BASE_AUTO_DAMPEN) is not None
    assert coordinator._site_dampening_tables == {}

    await _run(coordinator, True, base_auto=True, groups=GROUPS)
    assert _issue(hass, ISSUE_BASE_AUTO_DAMPEN) is None
    assert coordinator._base_auto_dampen_blocked is False
    assert set(coordinator._site_dampening_tables) == {"r1", "r2"}
    assert base_calls == []


async def test_a_conflicting_base_table_neither_warns_nor_stops_the_calculation(hass, coordinator, base_calls):
    coordinator._sites = SITES
    mismatched = {"x": [1.0] * 24, "y": [1.0] * 48}
    await _run(coordinator, False, granular=mismatched, groups=GROUPS)
    assert _issue(hass, ISSUE_GRANULAR_CONFLICT) is not None
    assert coordinator._site_dampening_tables == {}

    await _run(coordinator, True, granular=mismatched, groups=GROUPS)
    assert _issue(hass, ISSUE_GRANULAR_CONFLICT) is None
    assert set(coordinator._site_dampening_tables) == {"r1", "r2"}
    assert base_calls == []


async def test_the_manual_action_respects_it(hass, mock_config_entry, base_calls):
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(mock_config_entry, options={CONF_DAMPENING_SHADOW: True})
    coord = SolcastEnhancedCoordinator(hass, mock_config_entry)
    coord._sites = SITES
    with patch.object(coord, "_compute_dampening_slots", AsyncMock(return_value=SLOTS)):
        await coord.async_force_dampening_update()
    assert coord._dampening_table == SLOTS
    assert base_calls == []


async def test_the_sensors_and_diagnostics_say_so(coordinator, base_calls):
    coordinator._sites = SITES
    for shadow in (True, False):
        await _run(coordinator, shadow)
        attrs = coordinator.current_dampening_attributes
        assert attrs["shadow_mode"] is shadow
        assert attrs["pushed"] is not shadow
        assert coordinator.dampening_attributes["shadow_mode"] is shadow
        assert coordinator.diagnostics_snapshot()["dampening"]["shadow_mode"] is shadow
        assert coordinator.current_dampening == pytest.approx(0.8)


def test_it_is_off_unless_chosen():
    """An entry from an older release has no such option and must keep pushing."""

    def default(current):
        return next(m for m in _build_tuning_schema(current).schema if m.schema == CONF_DAMPENING_SHADOW).default()

    assert default({}) is False
    assert default({CONF_DAMPENING_SHADOW: True}) is True


def test_it_is_translated_in_every_locale():
    root = Path(__file__).parents[1] / "custom_components" / DOMAIN
    english = json.loads((root / "strings.json").read_text(encoding="utf-8"))
    paths = sorted((root / "translations").glob("*.json"))
    assert len(paths) == 11
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        for flow in ("config", "options"):
            for part in ("data", "data_description"):
                text = data[flow]["step"]["tuning"][part][CONF_DAMPENING_SHADOW]
                source = english[flow]["step"]["tuning"][part][CONF_DAMPENING_SHADOW]
                assert (text == source) is (path.stem == "en"), f"{path.name} {flow} {part}"
        # The repair notice names the field, so the two must use the same words.
        label = data["config"]["step"]["tuning"]["data"][CONF_DAMPENING_SHADOW]
        name = label.split("(")[0].split("（")[0].strip()
        assert name in data["issues"][ISSUE_BASE_AUTO_DAMPEN]["description"], path.name
