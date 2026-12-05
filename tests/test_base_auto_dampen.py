"""The base's own automatic dampening blocks our push: say so, and push once it is off.

Solcast PV Forecast refuses a manual ``set_dampening`` while its automatic dampening is
on, so nothing this integration computes reaches the forecast. That used to show only as
one log line. It is now a repair issue, and since turning the base's dampening off
empties its dampening table, the blocked push is retried at the next update instead of
after the six-hour interval.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers import issue_registry as ir

from custom_components.solcast_solar_enhanced.const import (
    CONF_DAMPENING_GATE,
    DAMPENING_INTERVAL_HOURS,
    DOMAIN,
    ISSUE_BASE_AUTO_DAMPEN,
)
from custom_components.solcast_solar_enhanced.coordinator import SolcastEnhancedCoordinator

NOW = 1_796_400_000
RID = "aaaa-1111"
SLOTS = [{"factor": 0.9} for _ in range(48)]


@pytest.fixture
def coordinator(hass, mock_config_entry):
    mock_config_entry.add_to_hass(hass)
    coord = SolcastEnhancedCoordinator(hass, mock_config_entry)
    coord._sites = [{"resource_id": RID}]
    return coord


async def _run(coordinator: SolcastEnhancedCoordinator, base_auto_dampen: bool) -> list[str | None]:
    """One dampening run with the base's automatic dampening on or off; returns pushed sites."""
    pushed: list[str | None] = []

    async def fake_push(factors, site=None):
        pushed.append(site)
        return True

    with (
        patch.object(coordinator, "_compute_dampening_slots", AsyncMock(return_value=SLOTS)),
        patch.object(coordinator, "_read_base_auto_dampen", return_value=base_auto_dampen),
        patch.object(coordinator, "_read_base_granular_factors", return_value=None),
        patch.object(coordinator, "_push_dampening", side_effect=fake_push),
    ):
        await coordinator._run_dampening({CONF_DAMPENING_GATE: False}, NOW, -37.9, 145.0)
    return pushed


def _issue(hass) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_BASE_AUTO_DAMPEN)


async def test_a_blocked_push_raises_the_issue(hass, coordinator):
    assert await _run(coordinator, base_auto_dampen=True) == []

    issue = _issue(hass)
    assert issue is not None
    assert issue.translation_key == ISSUE_BASE_AUTO_DAMPEN
    assert issue.severity == ir.IssueSeverity.WARNING
    assert issue.is_fixable is False
    assert coordinator._base_auto_dampen_blocked is True


async def test_no_issue_when_nothing_blocks_the_push(hass, coordinator):
    assert await _run(coordinator, base_auto_dampen=False) == [RID]
    assert _issue(hass) is None
    assert coordinator._base_auto_dampen_blocked is False


async def test_turning_it_off_clears_the_issue_and_pushes(hass, coordinator):
    await _run(coordinator, base_auto_dampen=True)
    assert _issue(hass) is not None

    assert await _run(coordinator, base_auto_dampen=False) == [RID]
    assert _issue(hass) is None
    assert coordinator._base_auto_dampen_blocked is False


async def test_the_warning_is_logged_once_per_block(hass, coordinator, caplog):
    """The issue is re-asserted every run; the log line is not repeated."""
    with caplog.at_level(logging.WARNING):
        await _run(coordinator, base_auto_dampen=True)
        await _run(coordinator, base_auto_dampen=True)
    assert sum("automatic dampening enabled" in r.getMessage() for r in caplog.records) == 1
    assert _issue(hass) is not None


@pytest.mark.parametrize(
    ("blocked", "base_on", "since_last_h", "due"),
    [
        # The block lifted: push now, not after the interval.
        (True, False, 0.5, True),
        # Still blocked: nothing to gain from running early.
        (True, True, 0.5, False),
        # Not blocked: only the interval decides.
        (False, False, 0.5, False),
        (False, False, DAMPENING_INTERVAL_HOURS, True),
        (True, True, DAMPENING_INTERVAL_HOURS, True),
    ],
    ids=["unblocked", "still_blocked", "not_due", "interval", "interval_while_blocked"],
)
async def test_dampening_due(hass, coordinator, blocked, base_on, since_last_h, due):
    coordinator._base_auto_dampen_blocked = blocked
    coordinator._last_dampening_ts = float(NOW)
    with patch.object(coordinator, "_read_base_auto_dampen", return_value=base_on):
        assert coordinator._dampening_due(NOW + int(since_last_h * 3600)) is due


async def test_teardown_clears_the_issue(hass, coordinator):
    """An options reload (e.g. turning our own dampening off) must not leave it behind."""
    await _run(coordinator, base_auto_dampen=True)
    assert _issue(hass) is not None
    await coordinator.async_teardown()
    assert _issue(hass) is None


def test_the_issue_is_translated_in_every_locale():
    root = Path(__file__).parents[1] / "custom_components" / DOMAIN
    english = json.loads((root / "strings.json").read_text(encoding="utf-8"))["issues"][ISSUE_BASE_AUTO_DAMPEN]
    assert english["title"] and english["description"]
    for path in sorted((root / "translations").glob("*.json")):
        text = json.loads(path.read_text(encoding="utf-8"))["issues"][ISSUE_BASE_AUTO_DAMPEN]
        assert text["title"] and text["description"], path.name
        if path.stem == "en":
            assert text == english
        else:
            assert text["description"] != english["description"], f"{path.name} is untranslated"
