"""Read a ``DeviceInfo`` the same way before and after Home Assistant 2026.12.

``DeviceInfo`` was a TypedDict until 2026.12 and is a dataclass from then on, where
reading it like a dict is deprecated (it stops working in 2027.12). The tests read it
through this helper, so moving the test pin across 2026.12 changes nothing here.
"""

from __future__ import annotations

from typing import Any


def device_info_fields(info: Any) -> dict[str, Any]:
    """Return the fields set on a ``DeviceInfo``, as a plain dict."""
    return dict(info) if isinstance(info, dict) else info.as_dict()
