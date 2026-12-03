"""Tests for the OWM client, including shared-session reuse."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from types import SimpleNamespace

import aiohttp
import pytest

from custom_components.solcast_solar_enhanced.solcast_api import (
    OpenMeteoClient,
    OWMAuthError,
    OWMClient,
    OWMConnectionError,
)

_OWM_PAYLOAD = {
    "main": {"temp": 12.3},
    "clouds": {"all": 75},
    "weather": [{"description": "broken clouds"}],
}


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def raise_for_status(self):
        pass

    async def json(self):
        return self._payload


class _FakeSession:
    """Minimal aiohttp.ClientSession stand-in that records calls."""

    def __init__(self, payload):
        self._payload = payload
        self.get_calls = 0
        self.last_params = None

    def get(self, url, params=None, timeout=None):
        self.get_calls += 1
        self.last_params = params
        return _FakeResponse(self._payload)


async def test_owm_fetch_parses_payload():
    session = _FakeSession(_OWM_PAYLOAD)
    client = OWMClient("key", -37.9, 145.0, session=session)
    result = await client.async_fetch()
    assert result == {"temp": 12.3, "clouds": 75, "description": "broken clouds"}


async def test_owm_fetch_reuses_injected_session():
    """The shared HA session is used directly — no per-fetch session created."""
    session = _FakeSession(_OWM_PAYLOAD)
    client = OWMClient("key", -37.9, 145.0, session=session)
    await client.async_fetch()
    await client.async_fetch()
    assert session.get_calls == 2
    assert session.last_params["appid"] == "key"


async def test_owm_fetch_handles_errors_gracefully():
    class _Boom(_FakeSession):
        def get(self, url, params=None, timeout=None):
            raise RuntimeError("network down")

    client = OWMClient("key", -37.9, 145.0, session=_Boom(_OWM_PAYLOAD))
    result = await client.async_fetch()
    # Unknown weather → None (fail-safe), NOT 0. A 0 would read as clear sky and
    # be trusted by the tuning/dampening clear-sky filters.
    assert result == {"temp": None, "clouds": None, "description": "unavailable"}


async def test_owm_validate_passes_on_success():
    """A working key returns normally, so the config flow can proceed."""
    session = _FakeSession(_OWM_PAYLOAD)
    client = OWMClient("key", -37.9, 145.0, session=session)
    assert await client.async_validate() is None
    assert session.get_calls == 1


@pytest.mark.parametrize("status", [401, 403])
async def test_owm_validate_maps_rejected_key_to_auth_error(status):
    """401/403 mean the key itself is bad — distinguishable from an outage."""

    class _Rejects(_FakeSession):
        def get(self, url, params=None, timeout=None):
            raise aiohttp.ClientResponseError(None, (), status=status)

    client = OWMClient("key", -37.9, 145.0, session=_Rejects(_OWM_PAYLOAD))
    with pytest.raises(OWMAuthError):
        await client.async_validate()


@pytest.mark.parametrize(
    "error",
    [
        aiohttp.ClientResponseError(None, (), status=500),
        aiohttp.ClientError("refused"),
        TimeoutError(),
    ],
)
async def test_owm_validate_maps_outage_to_connection_error(error):
    """Anything that is not a rejected key reads as 'could not connect'."""

    class _Down(_FakeSession):
        def get(self, url, params=None, timeout=None):
            raise error

    client = OWMClient("key", -37.9, 145.0, session=_Down(_OWM_PAYLOAD))
    with pytest.raises(OWMConnectionError):
        await client.async_validate()


async def test_owm_validate_raises_where_fetch_stays_silent():
    """The two entry points differ on purpose: validate reports, fetch absorbs.

    ``async_fetch`` must never raise — a transient outage mid-collection would
    otherwise abort the cycle — but that same silence would let the config flow
    store a key that can never work.
    """

    class _Down(_FakeSession):
        def get(self, url, params=None, timeout=None):
            raise aiohttp.ClientError("refused")

    client = OWMClient("key", -37.9, 145.0, session=_Down(_OWM_PAYLOAD))

    assert await client.async_fetch() == {"temp": None, "clouds": None, "description": "unavailable"}
    with pytest.raises(OWMConnectionError):
        await client.async_validate()


async def test_owm_fetch_missing_clouds_is_unknown_not_zero():
    """A success response lacking a clouds field yields None, not a false 0%."""
    session = _FakeSession({"main": {"temp": 9.0}, "weather": [{"description": "x"}]})
    client = OWMClient("key", -37.9, 145.0, session=session)
    result = await client.async_fetch()
    assert result["clouds"] is None
    assert result["temp"] == 9.0


async def test_owm_fetch_redacts_api_key_in_logs(caplog):
    """An error whose message embeds the request URL must not leak the key."""
    secret = "SUPERSECRETKEY123"

    class _Leaky(_FakeSession):
        def get(self, url, params=None, timeout=None):
            raise RuntimeError(
                f"401, message='Unauthorized', url='https://api.openweathermap.org/"
                f"data/2.5/weather?lat=-37.9&appid={secret}'"
            )

    client = OWMClient(secret, -37.9, 145.0, session=_Leaky(_OWM_PAYLOAD))
    with caplog.at_level(logging.WARNING):
        await client.async_fetch()
    assert secret not in caplog.text
    assert "***" in caplog.text


# ---------------------------------------------------------------------------
# Open-Meteo irradiance client
# ---------------------------------------------------------------------------

_NOON = int(datetime(2024, 6, 1, 12, 0, tzinfo=timezone.utc).timestamp())


def _minutely(payload):
    return {"minutely_15": payload}


# 15-min samples bracketing noon; the noon sample carries the distinctive values.
_OM_FORECAST = _minutely({
    "time": [
        "2024-06-01T11:30", "2024-06-01T11:45",
        "2024-06-01T12:00", "2024-06-01T12:15",
    ],
    "shortwave_radiation": [600.0, 650.0, 700.0, 680.0],
    "direct_normal_irradiance": [500.0, 520.0, 550.0, 540.0],
    "diffuse_radiation": [150.0, 155.0, 160.0, 158.0],
    "cloud_cover": [10, 12, 15, 18],
    "temperature_2m": [18.0, 18.5, 19.0, 19.2],
})


async def test_openmeteo_interval_averages_two_samples():
    """Half-hour mean = avg of the two preceding-mean samples (@period_end−15 and @period_end).

    For period_end = 12:00 those are 11:45 and 12:00 — averaging captures the whole
    half-hour, not just one 15-min half.
    """
    session = _FakeSession(_OM_FORECAST)
    client = OpenMeteoClient(-37.9, 145.0, session=session)
    result = await client.async_get_interval(_NOON)
    assert result == {
        "ghi": 675.0,    # (650 + 700) / 2
        "dni": 535.0,    # (520 + 550) / 2
        "dhi": 157.5,    # (155 + 160) / 2
        "clouds": 13.5,  # (12 + 15) / 2
        "temp": 18.75,   # (18.5 + 19.0) / 2
    }


async def test_openmeteo_interval_single_sample_when_one_missing():
    """Only one of the two tiling samples present ⇒ use it alone (don't grab an adjacent slot)."""
    payload = _minutely({
        "time": ["2024-06-01T12:00", "2024-06-01T12:15", "2024-06-01T12:30"],
        "shortwave_radiation": [700.0, 680.0, 660.0],
        "direct_normal_irradiance": [550.0, 540.0, 530.0],
        "diffuse_radiation": [160.0, 158.0, 156.0],
        "cloud_cover": [15, 18, 20],
        "temperature_2m": [19.0, 19.2, 19.4],
    })
    client = OpenMeteoClient(-37.9, 145.0, session=_FakeSession(payload))
    # Targets 11:45 (no sample within 7.5 min ⇒ skipped) and 12:00 (exact).
    result = await client.async_get_interval(_NOON)
    assert result == {"ghi": 700.0, "dni": 550.0, "dhi": 160.0, "clouds": 15.0, "temp": 19.0}


async def test_openmeteo_interval_out_of_tolerance_is_none():
    # All samples a full day away from the target → beyond the match tolerance.
    session = _FakeSession(_OM_FORECAST)
    client = OpenMeteoClient(-37.9, 145.0, session=session)
    result = await client.async_get_interval(_NOON + 86400)
    assert result == {"ghi": None, "dni": None, "dhi": None, "clouds": None, "temp": None}


async def test_openmeteo_interval_handles_errors_gracefully():
    class _Boom(_FakeSession):
        def get(self, url, params=None, timeout=None):
            raise RuntimeError("network down")

    client = OpenMeteoClient(-37.9, 145.0, session=_Boom(_OM_FORECAST))
    result = await client.async_get_interval(_NOON)
    assert result == {"ghi": None, "dni": None, "dhi": None, "clouds": None, "temp": None}


async def test_openmeteo_archive_parses_series():
    payload = {"hourly": {
        "time": ["2024-06-01T00:00", "2024-06-01T01:00"],
        "shortwave_radiation": [0.0, 5.0],
        "direct_normal_irradiance": [0.0, 3.0],
        "diffuse_radiation": [0.0, 2.0],
        "cloud_cover": [100, 90],
        "temperature_2m": [8.0, 8.5],
    }}
    client = OpenMeteoClient(-37.9, 145.0, session=_FakeSession(payload))
    rows = await client.async_get_archive("2024-06-01", "2024-06-01")
    assert len(rows) == 2
    assert rows[1] == {
        "epoch": int(datetime(2024, 6, 1, 1, 0, tzinfo=timezone.utc).timestamp()),
        "ghi": 5.0, "dni": 3.0, "dhi": 2.0, "clouds": 90.0, "temp": 8.5,
    }


async def test_openmeteo_intervals_reduce_several_slots_from_one_request():
    """The catch-up rides on the live request: no second call for slots missed earlier."""
    session = _FakeSession(_OM_FORECAST)
    client = OpenMeteoClient(-37.9, 145.0, session=session)
    got = await client.async_get_intervals([_NOON, _NOON - 1800, _NOON + 86400])
    assert session.get_calls == 1
    assert session.last_params["past_days"] == 2  # Reaches the catch-up window.
    assert got[_NOON]["ghi"] == 675.0  # (650 + 700) / 2
    assert got[_NOON - 1800]["ghi"] == 600.0  # Only the 11:30 sample tiles it: 11:15 is absent.
    assert got[_NOON + 86400] == {"ghi": None, "dni": None, "dhi": None, "clouds": None, "temp": None}


class _Flaky(_FakeSession):
    """Fails the first ``fails`` requests with ``exc``, then answers."""

    def __init__(self, payload, exc, fails=1):
        super().__init__(payload)
        self._exc, self._fails = exc, fails

    def get(self, url, params=None, timeout=None):
        self.get_calls += 1
        self.last_params = params
        if self.get_calls <= self._fails:
            raise self._exc
        return _FakeResponse(self._payload)


def _http_error(status):
    request = SimpleNamespace(real_url="https://api.open-meteo.com/v1/forecast")
    return aiohttp.ClientResponseError(request_info=request, history=(), status=status)


@pytest.fixture
def no_retry_pause(monkeypatch):
    monkeypatch.setattr("custom_components.solcast_solar_enhanced.solcast_api.OPENMETEO_RETRY_DELAY_S", 0.0)


@pytest.mark.parametrize(
    "exc",
    [TimeoutError(), aiohttp.ServerDisconnectedError(), aiohttp.ClientConnectionError("reset"), _http_error(503)],
    ids=["timeout", "disconnected", "connection", "http-503"],
)
async def test_openmeteo_retries_a_transient_failure_once(no_retry_pause, exc):
    session = _Flaky(_OM_FORECAST, exc)
    client = OpenMeteoClient(-37.9, 145.0, session=session)
    got = await client.async_get_interval(_NOON)
    assert session.get_calls == 2
    assert got["ghi"] == 675.0


@pytest.mark.parametrize("exc", [_http_error(400), _http_error(429), ValueError("bad json")], ids=["400", "429", "json"])
async def test_openmeteo_does_not_retry_what_would_fail_again(no_retry_pause, exc, caplog):
    session = _Flaky(_OM_FORECAST, exc)
    client = OpenMeteoClient(-37.9, 145.0, session=session)
    with caplog.at_level(logging.WARNING):
        got = await client.async_get_interval(_NOON)
    assert session.get_calls == 1
    assert got["ghi"] is None
    assert "Open-Meteo fetch failed" in caplog.text


async def test_openmeteo_gives_up_after_one_retry(no_retry_pause, caplog):
    session = _Flaky(_OM_FORECAST, TimeoutError(), fails=5)
    client = OpenMeteoClient(-37.9, 145.0, session=session)
    with caplog.at_level(logging.WARNING):
        got = await client.async_get_intervals([_NOON, _NOON - 1800])
    assert session.get_calls == 2
    assert got[_NOON]["ghi"] is None and got[_NOON - 1800]["ghi"] is None
    assert "Open-Meteo fetch failed: TimeoutError" in caplog.text


async def test_openmeteo_retry_waits_before_trying_again(monkeypatch):
    waits = []

    async def fake_sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr("custom_components.solcast_solar_enhanced.solcast_api.asyncio.sleep", fake_sleep)
    session = _Flaky(_OM_FORECAST, TimeoutError())
    await OpenMeteoClient(-37.9, 145.0, session=session).async_get_interval(_NOON)
    assert waits == [5.0]
