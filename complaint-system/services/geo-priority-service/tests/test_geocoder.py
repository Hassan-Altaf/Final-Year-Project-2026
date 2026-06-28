import asyncio

import pytest

from cs_common.errors import ValidationAppError
from geo_priority_service.services import geocoder


def test_coord_validation() -> None:
    with pytest.raises(ValidationAppError):
        asyncio.run(geocoder.reverse_geocode(999, 0))
    with pytest.raises(ValidationAppError):
        asyncio.run(geocoder.reverse_geocode(0, 999))


def test_short_address_builds_from_parts() -> None:
    data = {
        "display_name": "Mall Road, Lahore, Punjab, Pakistan",
        "address": {"road": "Mall Road", "city": "Lahore", "state": "Punjab"},
    }
    assert geocoder._short_address(data) == "Mall Road, Lahore, Punjab"


class _FakeResp:
    status_code = 200

    def json(self) -> dict:
        return {
            "display_name": "Mall Road, Lahore, Punjab, Pakistan",
            "address": {"road": "Mall Road", "city": "Lahore", "state": "Punjab"},
        }


class _FakeClient:
    def __init__(self, *a, **k) -> None: ...
    async def __aenter__(self):
        return self
    async def __aexit__(self, *a):
        return False
    async def get(self, *a, **k):
        return _FakeResp()


def test_reverse_geocode_maps_nominatim(monkeypatch) -> None:
    monkeypatch.setattr(geocoder.httpx, "AsyncClient", _FakeClient)
    result = asyncio.run(geocoder.reverse_geocode(31.5204, 74.3587))
    assert result["source"] == "nominatim"
    assert result["address"] and "Lahore" in result["address"]


def test_reverse_geocode_unavailable_on_error(monkeypatch) -> None:
    class _Boom:
        def __init__(self, *a, **k): ...
        async def __aenter__(self):
            raise RuntimeError("network down")
        async def __aexit__(self, *a):
            return False

    monkeypatch.setattr(geocoder.httpx, "AsyncClient", _Boom)
    result = asyncio.run(geocoder.reverse_geocode(31.5, 74.3))
    assert result["source"] == "unavailable" and result["address"] is None


class _FakeSearchResp:
    status_code = 200

    def json(self) -> list:
        return [{
            "lat": "31.4825",
            "lon": "74.3231",
            "display_name": "Model Town, Lahore, Punjab, Pakistan",
            "address": {"suburb": "Model Town", "city": "Lahore", "state": "Punjab"},
        }]


class _FakeSearchClient:
    def __init__(self, *a, **k) -> None: ...
    async def __aenter__(self):
        return self
    async def __aexit__(self, *a):
        return False
    async def get(self, *a, **k):
        return _FakeSearchResp()


def test_forward_geocode_maps_nominatim(monkeypatch) -> None:
    monkeypatch.setattr(geocoder.httpx, "AsyncClient", _FakeSearchClient)
    result = asyncio.run(geocoder.forward_geocode("Model Town, Lahore"))
    assert result["source"] == "nominatim"
    assert result["lat"] == pytest.approx(31.4825)
    assert result["address"] and "Lahore" in result["address"]


def test_forward_geocode_query_too_short() -> None:
    with pytest.raises(ValidationAppError):
        asyncio.run(geocoder.forward_geocode("ab"))
