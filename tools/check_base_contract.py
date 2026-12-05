#!/usr/bin/env python3
"""Check a Solcast PV Forecast release against the parts of it this integration relies on.

Solcast Solar Enhanced reads four things from Solcast PV Forecast (the base integration):

1. Its **rooftop sensors**, to find your sites: the ``resource_id``, ``capacity``,
   ``capacity_dc``, ``azimuth`` and ``tilt`` attributes.
2. The **detailed forecast** on its forecast sensor: the ``detailedForecast`` attribute and
   the per-site ``detailedForecast_<resource id>``, whose half-hour slots carry
   ``period_start``, ``pv_estimate``, ``pv_estimate10`` and ``pv_estimate90``.
3. The **undampened forecast** from its ``query_forecast_data`` action (fields
   ``start_date_time``, ``end_date_time``, ``undampened`` and ``site``), which answers
   with data only, as ``{"data": [...]}``.
4. Its **dampening**: the ``set_dampening`` action (fields ``damp_factor`` and ``site``),
   which turns granular (per-site) dampening on when it is given a site; the options read
   beside it (``auto_dampen``, ``site_damp`` and ``site_export_limit``); the ``all`` key of
   its dampening table; and the table itself, read through
   ``entry.runtime_data.coordinator.solcast.dampening.factors``.

This script reads a checkout of the base's source and checks each of them. It only parses
the source, so nothing in the base runs and Home Assistant is not needed. A static check
catches a key, field, action or attribute that was renamed or removed; it cannot see a
change in what an action does with them.

It then compares the base's version with the range the README's Compatibility table lists
as checked, so a new release is noticed even when everything still matches.

Usage:
    python tools/check_base_contract.py path/to/ha-solcast-solar [--readme README.md]

Exit status: 0 when the contract holds and the version is listed; 1 when the contract is
broken; 2 when it holds but the version is not listed yet (extend the README's range).

Standard library only.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

BASE_PACKAGE = Path("custom_components") / "solcast_solar"
BASE_DOMAIN = "solcast_solar"

QUERY_FIELDS = frozenset({"start_date_time", "end_date_time", "undampened", "site"})
SET_DAMPENING_FIELDS = frozenset({"damp_factor", "site"})
OPTION_KEYS = frozenset({"auto_dampen", "site_damp", "site_export_limit"})
FORECAST_KEYS = frozenset({"detailedForecast", "period_start", "pv_estimate", "pv_estimate10", "pv_estimate90"})
ROOFTOP_ATTRIBUTES = frozenset({"resource_id", "capacity", "capacity_dc", "azimuth", "tilt"})
RUNTIME_ATTRIBUTES = ("solcast", "dampening", "factors")

README_RANGE = re.compile(
    r"^\|\s*Solcast PV Forecast \(base integration\)\s*\|\s*(\d+\.\d+\.\d+) to (\d+\.\d+\.\d+) checked\s*\|", re.M
)

EXIT_OK = 0
EXIT_BROKEN = 1
EXIT_UNLISTED = 2


@dataclass(frozen=True)
class Check:
    """The outcome of one check."""

    name: str
    ok: bool
    detail: str


class Base:
    """The parsed source of one Solcast PV Forecast checkout."""

    def __init__(self, root: Path) -> None:
        """Parse every module of the base package under ``root``."""
        self.package = root / BASE_PACKAGE if (root / BASE_PACKAGE).is_dir() else root
        self.modules: dict[str, ast.Module] = {
            path.name: ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for path in sorted(self.package.glob("*.py"))
        }
        self.consts = _string_constants(self.modules.get("const.py"))

    def manifest(self) -> dict[str, object]:
        """The base's manifest.json."""
        loaded: dict[str, object] = json.loads((self.package / "manifest.json").read_text(encoding="utf-8"))
        return loaded

    def nodes(self) -> Iterator[ast.AST]:
        """Every AST node of every module."""
        for tree in self.modules.values():
            yield from ast.walk(tree)

    def names_for(self, value: str) -> set[str]:
        """The const.py names whose value is ``value``."""
        return {name for name, v in self.consts.items() if v == value}

    def value_of(self, node: ast.expr) -> str | None:
        """The string a key expression stands for: a literal, or a const.py name."""
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.Name):
            return self.consts.get(node.id)
        return None


def _string_constants(tree: ast.Module | None) -> dict[str, str]:
    """Module-level ``NAME = "value"`` (or ``NAME: Final[str] = "value"``) assignments."""
    out: dict[str, str] = {}
    for node in tree.body if tree else []:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target, value = node.targets[0].id, node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            target, value = node.target.id, node.value
        else:
            continue
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            out[target] = value.value
    return out


def _service_fields(text: str) -> dict[str, set[str]]:
    """Each action in a services.yaml and its field names (only the structure needed here)."""
    services: dict[str, set[str]] = {}
    current: str | None = None
    fields_indent: int | None = None
    field_indent: int | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        key = line.strip().split(":", 1)[0]
        if indent == 0:
            current = key if line.endswith(":") else None
            if current:
                services[current] = set()
            fields_indent = field_indent = None
        elif current is None:
            continue
        elif fields_indent is not None and indent > fields_indent:
            field_indent = field_indent if field_indent is not None else indent
            if indent == field_indent:
                services[current].add(key)
        elif key == "fields":
            fields_indent, field_indent = indent, None
        else:
            fields_indent = field_indent = None
    return services


# ---------------------------------------------------------------------------
# The checks
# ---------------------------------------------------------------------------


def check_domain(base: Base) -> Check:
    """The integration still calls itself ``solcast_solar``."""
    domain = base.manifest().get("domain")
    return Check("domain", domain == BASE_DOMAIN, f"manifest domain is {domain!r}")


def check_actions(base: Base) -> Check:
    """Both actions exist with the fields this integration passes."""
    path = base.package / "services.yaml"
    services = _service_fields(path.read_text(encoding="utf-8")) if path.is_file() else {}
    problems = []
    for action, wanted in (("query_forecast_data", QUERY_FIELDS), ("set_dampening", SET_DAMPENING_FIELDS)):
        if action not in services:
            problems.append(f"{action} is not in services.yaml")
        elif missing := wanted - services[action]:
            problems.append(f"{action} lacks {sorted(missing)}")
        if not base.names_for(action):
            problems.append(f"no const.py name has the value {action!r}")
    return Check("actions and their fields", not problems, "; ".join(problems) or "query_forecast_data, set_dampening")


def check_query_response(base: Base) -> Check:
    """``query_forecast_data`` answers with data only, as ``{"data": [...]}``."""
    action_names = base.names_for("query_forecast_data")
    data_only = False
    for node in base.nodes():
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if (
                    isinstance(key, ast.Name)
                    and key.id in action_names
                    and "SupportsResponse.ONLY" in ast.unparse(value)
                ):
                    data_only = True
    returns_data = any(
        isinstance(node, ast.Return)
        and isinstance(node.value, ast.Dict)
        and any(isinstance(k, ast.Constant) and k.value == "data" for k in node.value.keys)
        for node in base.nodes()
    )
    problems = []
    if not data_only:
        problems.append("query_forecast_data is not registered with SupportsResponse.ONLY")
    if not returns_data:
        problems.append('no action returns {"data": ...}')
    return Check("undampened forecast response", not problems, "; ".join(problems) or 'data only, {"data": [...]}')


def check_option_keys(base: Base) -> Check:
    """The options read beside the push keep their keys."""
    missing = sorted(OPTION_KEYS - set(base.consts.values()))
    return Check("option keys", not missing, f"missing {missing}" if missing else ", ".join(sorted(OPTION_KEYS)))


def check_forecast_attributes(base: Base) -> Check:
    """The detailed forecast keeps its attribute and slot keys, and the per-site attribute its shape."""
    problems = []
    if missing := sorted(FORECAST_KEYS - set(base.consts.values())):
        problems.append(f"missing {missing}")
    detailed = base.names_for("detailedForecast")
    per_site = False
    for node in base.nodes():
        if isinstance(node, ast.JoinedStr) and len(node.values) >= 2:
            first, second = node.values[0], node.values[1]
            if (
                isinstance(first, ast.FormattedValue)
                and isinstance(first.value, ast.Name)
                and first.value.id in detailed
                and isinstance(second, ast.Constant)
                and isinstance(second.value, str)
                and second.value[:1] in ("_", "-")
            ):
                per_site = True
    if not per_site:
        problems.append("no per-site key built as detailedForecast_<id> or detailedForecast-<id>")
    return Check("detailed forecast", not problems, "; ".join(problems) or "detailedForecast + detailedForecast_<id>")


def check_rooftop_attributes(base: Base) -> Check:
    """The rooftop sensors still expose what site discovery reads."""
    best: set[str] = set()
    for node in base.nodes():
        if isinstance(node, ast.Dict):
            keys = {base.value_of(k) for k in node.keys if k is not None} - {None}
            if "resource_id" in keys and len(keys & ROOFTOP_ATTRIBUTES) > len(best & ROOFTOP_ATTRIBUTES):
                best = {k for k in keys if k}
    missing = sorted(ROOFTOP_ATTRIBUTES - best)
    return Check(
        "rooftop attributes", not missing, f"missing {missing}" if missing else ", ".join(sorted(ROOFTOP_ATTRIBUTES))
    )


def check_runtime_path(base: Base) -> Check:
    """``entry.runtime_data.coordinator.solcast.dampening.factors`` still leads to the table."""
    runtime = any(
        isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Attribute) and t.attr == "runtime_data" for t in node.targets)
        and isinstance(node.value, ast.Call)
        and any(kw.arg == "coordinator" for kw in node.value.keywords)
        for node in base.nodes()
    )
    assigned = set()
    for node in base.nodes():
        targets = (
            node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        )
        for t in targets:
            if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self":
                assigned.add(t.attr)
    problems = [] if runtime else ["entry.runtime_data is not built with coordinator="]
    if missing := [a for a in RUNTIME_ATTRIBUTES if a not in assigned]:
        problems.append(f"no self.{', self.'.join(missing)} assigned")
    return Check(
        "runtime path to the dampening table",
        not problems,
        "; ".join(problems) or "coordinator.solcast.dampening.factors",
    )


def check_site_push_turns_granular_on(base: Base) -> Check:
    """A ``set_dampening`` with a site still switches granular dampening on."""
    site_damp = base.names_for("site_damp")
    found = any(
        isinstance(node, ast.Assign)
        and isinstance(node.value, ast.Constant)
        and node.value.value is True
        and any(isinstance(t, ast.Subscript) and base.value_of(t.slice) == "site_damp" for t in node.targets)
        for node in base.nodes()
    ) and bool(site_damp)
    return Check("per-site push turns granular on", found, "[SITE_DAMP] = True" if found else "no [site_damp] = True")


def check_all_key(base: Base) -> Check:
    """The dampening table still treats an ``all`` entry specially (the conflict check reads it)."""
    tree = base.modules.get("dampen.py")
    found = tree is not None and any(
        isinstance(node, (ast.Name, ast.Constant)) and base.value_of(node) == "all" for node in ast.walk(tree)
    )
    return Check("granular 'all' key", found, "dampen.py uses 'all'" if found else "dampen.py no longer uses 'all'")


CHECKS: tuple[Callable[[Base], Check], ...] = (
    check_domain,
    check_actions,
    check_query_response,
    check_option_keys,
    check_forecast_attributes,
    check_rooftop_attributes,
    check_runtime_path,
    check_site_push_turns_granular_on,
    check_all_key,
)


# ---------------------------------------------------------------------------
# Version against the README
# ---------------------------------------------------------------------------


def _version(text: str) -> tuple[tuple[int, ...], bool]:
    """``(release numbers, is_prerelease)`` for a version such as ``4.7.0`` or ``4.8.0b1``."""
    match = re.match(r"v?(\d+(?:\.\d+)*)(.*)", text.strip())
    if not match:
        raise ValueError(f"not a version: {text!r}")
    return tuple(int(p) for p in match.group(1).split(".")), bool(match.group(2))


def checked_range(readme: Path) -> tuple[str, str]:
    """The ``low to high`` range the README's Compatibility table lists as checked."""
    match = README_RANGE.search(readme.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"{readme} has no 'Solcast PV Forecast (base integration) | A to B checked' row")
    return match.group(1), match.group(2)


def check_listed(version: str, readme: Path) -> Check:
    """Whether the README already lists this version as checked."""
    low, high = checked_range(readme)
    number, prerelease = _version(version)
    if prerelease:
        return Check("listed in the README", True, f"{version} is a pre-release; the README lists releases only")
    listed = _version(low)[0] <= number <= _version(high)[0]
    detail = f"{version} is within {low} to {high}" if listed else f"{version} is outside {low} to {high}"
    return Check("listed in the README", listed, detail)


# ---------------------------------------------------------------------------


def run(root: Path, readme: Path | None) -> int:
    """Run every check, print the results and return the exit status."""
    base = Base(root)
    version = str(base.manifest().get("version", "?"))
    results = [check(base) for check in CHECKS]
    listed = check_listed(version, readme) if readme else None
    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"

    print(f"Solcast PV Forecast {version} ({base.package})")
    for result in [*results, *([listed] if listed else [])]:
        print(f"  {'ok  ' if result.ok else 'FAIL'}  {result.name}: {result.detail}")
        if in_actions and not result.ok:
            print(f"::error title=Base {version}: {result.name}::{result.detail}")

    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as out:
            out.write(f"### Solcast PV Forecast {version}\n\n| Check | Result |\n|---|---|\n")
            for result in [*results, *([listed] if listed else [])]:
                out.write(f"| {result.name} | {'ok' if result.ok else '**failed**'}: {result.detail} |\n")

    if not all(r.ok for r in results):
        print("The contract is broken: this release changes something Solcast Solar Enhanced relies on.")
        return EXIT_BROKEN
    if listed and not listed.ok:
        print("The contract holds. Extend the README's Compatibility range to list this version.")
        return EXIT_UNLISTED
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("base", type=Path, help="a checkout of BJReplay/ha-solcast-solar (or its package directory)")
    parser.add_argument("--readme", type=Path, help="README.md whose Compatibility table lists the checked range")
    args = parser.parse_args(argv)
    return run(args.base, args.readme)


if __name__ == "__main__":
    sys.exit(main())
