"""Test the shared entity bases in entity.py.

These paths are hard to reach through the concrete sensors — the restore bridge
only runs while an entity is being added to hass, and the coordinator-update
callback is invoked by the coordinator rather than by any test that reads a
``native_value``. They are exercised here directly.
"""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import ast
from pathlib import Path

import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.solcast_solar_enhanced import entity as entity_module
from custom_components.solcast_solar_enhanced.const import DOMAIN
from custom_components.solcast_solar_enhanced.entity import (
    RestoringSensorEntity,
    SolcastEnhancedEntity,
    SolcastEnhancedSiteEntity,
    async_register_main_device,
    main_device_info,
)
from tests.device_info import device_info_fields


def _entry() -> MagicMock:
    entry = MagicMock()
    entry.entry_id = "abc123"
    return entry


# ---------------------------------------------------------------------------
# SolcastEnhancedEntity
# ---------------------------------------------------------------------------

def test_unique_id_and_device_identify_the_integration():
    e = SolcastEnhancedEntity(MagicMock(), _entry(), "some_key")
    assert e.unique_id == f"{DOMAIN}_abc123_some_key"
    assert device_info_fields(e.device_info)["identifiers"] == {(DOMAIN, "abc123")}


def test_coordinator_update_refreshes_cache_then_writes_state():
    """The callback must refresh cached state *before* publishing it.

    Writing first would publish the previous value on every update, so the order
    is asserted rather than just the two calls happening.
    """
    calls: list[str] = []
    e = SolcastEnhancedEntity(MagicMock(), _entry(), "k")
    with (
        patch.object(
            SolcastEnhancedEntity, "_update_from_coordinator", side_effect=lambda: calls.append("refresh")
        ),
        patch.object(SolcastEnhancedEntity, "async_write_ha_state", side_effect=lambda: calls.append("write")),
    ):
        e._handle_coordinator_update()
    assert calls == ["refresh", "write"]


def test_base_update_from_coordinator_is_a_no_op():
    """The default hook exists for subclasses to override and must not raise."""
    assert SolcastEnhancedEntity(MagicMock(), _entry(), "k")._update_from_coordinator() is None


# ---------------------------------------------------------------------------
# RestoringSensorEntity
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("stored", "expected"),
    [
        (SimpleNamespace(native_value=4.25), 4.25),
        (SimpleNamespace(native_value="3.5"), 3.5),  # recorder may hand back a string
        (SimpleNamespace(native_value=None), None),  # nothing usable stored
        (SimpleNamespace(native_value="unknown"), None),  # unparseable → ignored, not raised
        (None, None),  # recorder kept nothing at all
    ],
)
async def test_restore_bridges_the_gap_after_a_restart(stored, expected):
    """The last recorded value is adopted when it parses, and never crashes setup."""
    e = RestoringSensorEntity(MagicMock(), _entry(), "k")
    with (
        patch.object(CoordinatorEntity, "async_added_to_hass", new=AsyncMock()),
        patch.object(RestoringSensorEntity, "async_get_last_sensor_data", new=AsyncMock(return_value=stored)),
    ):
        await e.async_added_to_hass()
    assert e._restored_value == expected
    # With no live value the restored one is what the sensor reports.
    assert e.native_value == expected


def test_live_value_defaults_to_none():
    """Subclasses supply the live reading; the base has none of its own."""
    assert RestoringSensorEntity(MagicMock(), _entry(), "k")._live_value() is None


# ---------------------------------------------------------------------------
# SolcastEnhancedSiteEntity
# ---------------------------------------------------------------------------

async def test_site_entity_gets_its_own_device_linked_to_the_main_one(hass, mock_config_entry):
    """The array device links to the main device by its registry id.

    ``via_device_id`` must be the id of the device actually registered for this
    entry, not merely any string, so the main device is registered for real.
    """
    mock_config_entry.add_to_hass(hass)
    main = async_register_main_device(hass, mock_config_entry)
    e = SolcastEnhancedSiteEntity(SimpleNamespace(hass=hass), mock_config_entry, "site-1", "Ground Array", "site_output")
    entry_id = mock_config_entry.entry_id
    info = device_info_fields(e.device_info)
    assert e.unique_id == f"{DOMAIN}_{entry_id}_site_output_site-1"
    assert info["identifiers"] == {(DOMAIN, f"{entry_id}_site-1")}
    assert info["name"] == "Ground Array"
    assert info["via_device_id"] == main.id
    assert "via_device" not in info


async def test_site_entity_requires_the_main_device(hass, mock_config_entry):
    """Setup registers the main device first; without it the link cannot resolve."""
    mock_config_entry.add_to_hass(hass)
    with pytest.raises(ValueError):
        SolcastEnhancedSiteEntity(SimpleNamespace(hass=hass), mock_config_entry, "site-1", "Ground", "site_output")


# ---------------------------------------------------------------------------
# Main device registration (DeviceInfo is a dataclass from HA 2026.12)
# ---------------------------------------------------------------------------


async def test_main_device_is_registered_as_main_device_info_describes(hass, mock_config_entry):
    """The registry entry and the entities' ``DeviceInfo`` describe the same device."""
    mock_config_entry.add_to_hass(hass)
    device = async_register_main_device(hass, mock_config_entry)
    info = device_info_fields(main_device_info(mock_config_entry))
    assert info == {
        "identifiers": device.identifiers,
        "name": device.name,
        "manufacturer": device.manufacturer,
        "model": device.model,
        "entry_type": device.entry_type,
    }


async def test_main_device_registration_does_not_unpack_device_info(hass, mock_config_entry, monkeypatch):
    """Unpacking a ``DeviceInfo`` is deprecated from HA 2026.12 and stops working in 2027.12.

    The test pin predates 2026.12, so a ``DeviceInfo`` stand-in that refuses dict-style
    access plays the dataclass. Registration must not touch it.
    """

    class _DataclassDeviceInfo:
        def __init__(self, **fields):
            self.__dict__.update(fields)

        def keys(self):
            raise AssertionError("DeviceInfo unpacked")

        def __getitem__(self, key):
            raise AssertionError(f"DeviceInfo[{key!r}] read")

    monkeypatch.setattr(entity_module, "DeviceInfo", _DataclassDeviceInfo)
    mock_config_entry.add_to_hass(hass)
    device = async_register_main_device(hass, mock_config_entry)
    assert device.identifiers == {(DOMAIN, mock_config_entry.entry_id)}


def test_no_device_info_is_unpacked_in_the_component():
    """No ``**`` unpacking of a ``DeviceInfo`` anywhere: the registry takes the fields one by one."""
    root = Path(__file__).parents[1] / "custom_components" / DOMAIN
    offenders = []
    for path in sorted(root.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    text = ast.unparse(kw.value) if kw.arg is None else ""
                    if "device_info" in text.lower() or "deviceinfo" in text.lower():
                        offenders.append(f"{path.name}:{node.lineno} **{text}")
    assert offenders == []

