import asyncio
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from services.alpha_vantage_service import ExchangeService, settings


def rate(value="83.71"):
    return {"Realtime Currency Exchange Rate": {"5. Exchange Rate": value}}


@pytest.fixture
def service(monkeypatch):
    monkeypatch.setattr(settings, "alpha_vantage_api_key", "test-key")
    instance = ExchangeService()
    instance.REQUEST_INTERVAL = 0
    instance.adapter.get_rate = AsyncMock(return_value=rate())
    return instance


@pytest.mark.asyncio
async def test_cache_and_concurrent_requests_use_one_fetch(service):
    results = await asyncio.gather(*(service.get_rates() for _ in range(5)))
    assert service.adapter.get_rate.await_count == 3
    assert results[0].rates == {"USD": 83.71, "EUR": 83.71, "CNY": 83.71}
    assert all(result.updated_at == results[0].updated_at for result in results)
    assert not results[0].stale
    assert service.CACHE_TTL == 21600


@pytest.mark.asyncio
async def test_expired_cache_is_refreshed(service):
    await service.get_rates()
    service._expires_at = 0
    service.adapter.get_rate.return_value = rate("90")
    result = await service.get_rates()
    assert result.rates["USD"] == 90
    assert not result.stale
    assert service.adapter.get_rate.await_count == 6


@pytest.mark.asyncio
async def test_failed_partial_refresh_keeps_last_complete_cache(service):
    original = await service.get_rates()
    service._expires_at = 0
    service.adapter.get_rate.side_effect = [rate("90"), {"Information": "quota exceeded"}]
    stale = await service.get_rates()
    assert stale.stale
    assert stale.message
    assert stale.rates == original.rates
    assert stale.updated_at == original.updated_at
    await service.get_rates()
    assert service.adapter.get_rate.await_count == 5


@pytest.mark.asyncio
@pytest.mark.parametrize("response", [
    {"Information": "quota exceeded"},
    {"Note": "burst limit"},
    {"Error Message": "invalid key"},
    rate("NaN"),
    rate("-1"),
    rate("not-a-number"),
])
async def test_provider_errors_return_503_and_cool_down(service, response):
    service.adapter.get_rate.return_value = response
    for _ in range(2):
        with pytest.raises(HTTPException) as error:
            await service.get_rates()
        assert error.value.status_code == 503
        assert "test-key" not in error.value.detail
        assert int(error.value.headers["Retry-After"]) > 0
    service.adapter.get_rate.assert_awaited_once()


@pytest.mark.asyncio
async def test_missing_key_does_not_call_provider(service, monkeypatch):
    monkeypatch.setattr(settings, "alpha_vantage_api_key", "")
    with pytest.raises(HTTPException) as error:
        await service.get_rates()
    assert error.value.status_code == 503
    assert "не настроен ключ" in error.value.detail
    service.adapter.get_rate.assert_not_awaited()


@pytest.mark.asyncio
async def test_timeout_returns_friendly_error_and_can_recover(service):
    service.adapter.get_rate.side_effect = TimeoutError()
    with pytest.raises(HTTPException) as error:
        await service.get_rates()
    assert error.value.status_code == 503
    service._retry_at = 0
    service.adapter.get_rate.side_effect = None
    assert not (await service.get_rates()).stale


@pytest.mark.asyncio
async def test_calls_are_spaced_apart(service, monkeypatch):
    service.REQUEST_INTERVAL = 1.1
    sleep = AsyncMock()
    monkeypatch.setattr("services.alpha_vantage_service.asyncio.sleep", sleep)
    await service.get_rates()
    assert sleep.await_count == 2
    assert all(0 < call.args[0] <= 1.1 for call in sleep.await_args_list)


def test_routes_share_the_same_cache():
    from api.routers.alpha_vantage_router import service as info_service
    from api.routers.categories import service as category_service

    assert info_service is category_service
