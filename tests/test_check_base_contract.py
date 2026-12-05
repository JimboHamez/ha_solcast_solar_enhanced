"""tools/check_base_contract.py: each break in the base it is meant to catch, it catches.

The fake base below is the smallest source tree that holds the whole contract, in the shape
the real releases use. Each case breaks one thing and expects exactly that check to fail, so
a check that has gone blind (or one that fails on everything) shows. The script was also run
against the real releases: 4.5.2 to 4.7.0 pass, and 4.4.x fails the dampening-table checks,
since per-site dampening came later.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
_spec = importlib.util.spec_from_file_location("check_base_contract", ROOT / "tools" / "check_base_contract.py")
assert _spec and _spec.loader
cbc = importlib.util.module_from_spec(_spec)
sys.modules["check_base_contract"] = cbc
_spec.loader.exec_module(cbc)

FILES = {
    "manifest.json": json.dumps({"domain": "solcast_solar", "version": "4.7.0"}),
    "const.py": """
from typing import Final
ALL: Final[str] = "all"
AUTO_DAMPEN: Final[str] = "auto_dampen"
AZIMUTH: Final[str] = "azimuth"
CAPACITY: Final[str] = "capacity"
CAPACITY_DC: Final[str] = "capacity_dc"
DETAILED_FORECAST: Final[str] = "detailedForecast"
ESTIMATE: Final[str] = "pv_estimate"
ESTIMATE10: Final[str] = "pv_estimate10"
ESTIMATE90: Final[str] = "pv_estimate90"
PERIOD_START: Final[str] = "period_start"
RESOURCE_ID: Final[str] = "resource_id"
SERVICE_QUERY_FORECAST_DATA: Final[str] = "query_forecast_data"
SERVICE_SET_DAMPENING: Final[str] = "set_dampening"
SITE_DAMP: Final[str] = "site_damp"
SITE_EXPORT_LIMIT: Final[str] = "site_export_limit"
TILT: Final[str] = "tilt"
""",
    "services.yaml": """
query_forecast_data:
  name: Query forecast data
  fields:
    start_date_time:
      required: true
    end_date_time:
      required: true
    undampened:
      required: false
    site:
      required: false

set_dampening:
  name: Set dampening
  fields:
    damp_factor:
      required: true
    site:
      required: false

get_options:
  name: Get options
""",
    "actions.py": """
from homeassistant.core import SupportsResponse
from .const import SERVICE_QUERY_FORECAST_DATA, SERVICE_SET_DAMPENING, SITE_DAMP

ACTIONS = {
    SERVICE_QUERY_FORECAST_DATA: {"supports_response": SupportsResponse.ONLY},
    SERVICE_SET_DAMPENING: {"supports_response": SupportsResponse.NONE},
}


async def async_query(call):
    return {"data": []}


def set_dampening(opt, site):
    if site:
        opt[SITE_DAMP] = True
""",
    "forecast.py": """
from .const import AZIMUTH, CAPACITY, CAPACITY_DC, DETAILED_FORECAST, RESOURCE_ID, TILT


def attributes(sites, result):
    for site in sites:
        result[f"{DETAILED_FORECAST}_{site[RESOURCE_ID].replace('-', '_')}"] = []


def rooftop(_site):
    return {
        RESOURCE_ID: _site.get(RESOURCE_ID),
        CAPACITY: _site.get(CAPACITY),
        CAPACITY_DC: _site.get(CAPACITY_DC),
        AZIMUTH: _site.get(AZIMUTH),
        TILT: _site.get(TILT),
    }
""",
    "__init__.py": """
def setup(entry, coordinator):
    entry.runtime_data = _SolcastData(coordinator=coordinator)
""",
    "coordinator.py": """
class Coordinator:
    def __init__(self, solcast):
        self.solcast = solcast
""",
    "solcastapi.py": """
class SolcastApi:
    def __init__(self, dampening):
        self.dampening = dampening
""",
    "dampen.py": """
from .const import ALL


class Dampening:
    def __init__(self):
        self.factors: dict[str, list[float]] = {}

    def granular_all(self):
        return self.factors.get(ALL)
""",
}
README = "| Component | Version |\n|---|---|\n| Solcast PV Forecast (base integration) | 4.5.2 to 4.7.0 checked |\n"


def _base(tmp_path: Path, changes: dict[str, tuple[str, str]] | None = None, version: str = "4.7.0") -> Path:
    """Write the fake base under a repo-shaped root, with ``{file: (old, new)}`` changes applied."""
    package = tmp_path / "base" / "custom_components" / "solcast_solar"
    package.mkdir(parents=True)
    for name, text in FILES.items():
        if name == "manifest.json":
            text = json.dumps({"domain": "solcast_solar", "version": version})
        if changes and name in changes:
            old, new = changes[name]
            assert text.count(old) == 1, (name, old)
            text = text.replace(old, new)
        (package / name).write_text(text, encoding="utf-8")
    (tmp_path / "README.md").write_text(README, encoding="utf-8")
    return tmp_path / "base"


def _failures(root: Path) -> set[str]:
    base = cbc.Base(root)
    return {r.name for r in (check(base) for check in cbc.CHECKS) if not r.ok}


def test_the_fake_base_holds_the_whole_contract(tmp_path, capsys):
    root = _base(tmp_path)
    assert _failures(root) == set()
    assert cbc.run(root, tmp_path / "README.md") == cbc.EXIT_OK
    assert "FAIL" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("changes", "fails"),
    [
        ({"manifest.json": ('"solcast_solar"', '"solcast_pv"')}, "domain"),
        ({"services.yaml": ("    damp_factor:\n", "    factors:\n")}, "actions and their fields"),
        ({"services.yaml": ("    undampened:\n", "    raw:\n")}, "actions and their fields"),
        ({"services.yaml": ("set_dampening:\n", "set_damping:\n")}, "actions and their fields"),
        ({"const.py": ('"set_dampening"', '"set_damping"')}, "actions and their fields"),
        ({"actions.py": ("SupportsResponse.ONLY", "SupportsResponse.OPTIONAL")}, "undampened forecast response"),
        ({"actions.py": ('return {"data": []}', 'return {"forecasts": []}')}, "undampened forecast response"),
        ({"const.py": ('"auto_dampen"', '"auto_dampening"')}, "option keys"),
        ({"const.py": ('SITE_EXPORT_LIMIT: Final[str] = "site_export_limit"\n', "")}, "option keys"),
        ({"const.py": ('"detailedForecast"', '"detailed_forecast"')}, "detailed forecast"),
        ({"const.py": ('ESTIMATE10: Final[str] = "pv_estimate10"\n', "")}, "detailed forecast"),
        ({"forecast.py": ('f"{DETAILED_FORECAST}_{', 'f"{DETAILED_FORECAST}.{')}, "detailed forecast"),
        ({"forecast.py": ("        CAPACITY_DC: _site.get(CAPACITY_DC),\n", "")}, "rooftop attributes"),
        (
            {"__init__.py": ("_SolcastData(coordinator=coordinator)", "_SolcastData(coord=coordinator)")},
            "runtime path to the dampening table",
        ),
        (
            {"solcastapi.py": ("self.dampening = dampening", "self.damp = dampening")},
            "runtime path to the dampening table",
        ),
        (
            {"dampen.py": ("self.factors: dict[str, list[float]] = {}", "self.table: dict[str, list[float]] = {}")},
            "runtime path to the dampening table",
        ),
        ({"actions.py": ("opt[SITE_DAMP] = True", "opt[SITE_DAMP] = False")}, "per-site push turns granular on"),
        ({"dampen.py": ("return self.factors.get(ALL)", "return self.factors")}, "granular 'all' key"),
    ],
    ids=lambda v: next(iter(v)) if isinstance(v, dict) else v,
)
def test_each_break_fails_its_own_check(tmp_path, changes, fails):
    root = _base(tmp_path, changes)
    assert _failures(root) == {fails}
    assert cbc.run(root, tmp_path / "README.md") == cbc.EXIT_BROKEN


@pytest.mark.parametrize(
    ("version", "status"),
    [
        ("4.5.2", cbc.EXIT_OK),
        ("4.7.0", cbc.EXIT_OK),
        ("4.7.1", cbc.EXIT_UNLISTED),
        ("4.5.1", cbc.EXIT_UNLISTED),
        ("4.8.0b1", cbc.EXIT_OK),
    ],
)
def test_a_new_release_is_flagged_until_the_readme_lists_it(tmp_path, version, status):
    root = _base(tmp_path, version=version)
    assert cbc.run(root, tmp_path / "README.md") == status


def test_a_broken_contract_outranks_an_unlisted_version(tmp_path):
    root = _base(tmp_path, {"const.py": ('"auto_dampen"', '"auto_dampening"')}, version="4.9.0")
    assert cbc.run(root, tmp_path / "README.md") == cbc.EXIT_BROKEN


def test_without_a_readme_only_the_contract_counts(tmp_path):
    assert cbc.run(_base(tmp_path, version="4.9.0"), None) == cbc.EXIT_OK


def test_the_repo_readme_lists_a_checked_range():
    """The workflow reads this row; a reworded row would break it silently."""
    low, high = cbc.checked_range(ROOT / "README.md")
    assert cbc._version(low)[0] <= cbc._version(high)[0]


def test_a_readme_without_the_row_is_an_error(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("| Home Assistant | 2026.8.0+ |\n", encoding="utf-8")
    with pytest.raises(ValueError, match="checked"):
        cbc.checked_range(readme)


def test_github_annotations_and_summary(tmp_path, monkeypatch, capsys):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    root = _base(tmp_path, {"const.py": ('"site_damp"', '"granular"')})
    assert cbc.run(root, tmp_path / "README.md") == cbc.EXIT_BROKEN
    out = capsys.readouterr().out
    assert "::error title=Base 4.7.0: option keys::" in out
    assert "::error title=Base 4.7.0: per-site push turns granular on::" in out
    assert "| option keys | **failed**" in summary.read_text(encoding="utf-8")


# A subprocess that cannot import Home Assistant, as on a CI runner with only Python.
_WITHOUT_HA = """
import runpy, sys
class _NoHomeAssistant:
    def find_spec(self, name, path=None, target=None):
        if name == "homeassistant" or name.startswith("homeassistant."):
            raise ImportError(f"Home Assistant is not installed: {name}")
sys.meta_path.insert(0, _NoHomeAssistant())
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def test_it_runs_with_the_standard_library_only(tmp_path):
    """The workflow runs it on a bare runner: no Home Assistant, no pip install."""
    root = _base(tmp_path)
    script = str(ROOT / "tools" / "check_base_contract.py")
    done = subprocess.run(
        [sys.executable, "-I", "-c", _WITHOUT_HA, script, str(root), "--readme", str(tmp_path / "README.md")],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == cbc.EXIT_OK, done.stdout + done.stderr
