import asyncio
import math
import time
from datetime import datetime, timezone

from fastapi import HTTPException

from adapters.alpha_vantage_adapter import AlphaVantageAdapter
from config import settings
from models.info.exchange import ExchangeDto


class ExchangeService:
    CACHE_TTL = 6 * 60 * 60
    RETRY_DELAY = 15 * 60
    REQUEST_INTERVAL = 1.1

    def __init__(self):
        self.adapter = AlphaVantageAdapter()
        self._lock = asyncio.Lock()
        self._cached = None
        self._expires_at = 0
        self._retry_at = 0
        self._last_request_at = None
        self._error = "Курсы валют временно недоступны. Попробуйте позже."

    async def _fetch_rate(self, currency: str):
        if self._last_request_at is not None:
            delay = self.REQUEST_INTERVAL - (time.monotonic() - self._last_request_at)
            if delay > 0:
                await asyncio.sleep(delay)
        self._last_request_at = time.monotonic()
        data = await self.adapter.get_rate(currency, "RUB")
        if "Information" in data or "Note" in data:
            raise ValueError("provider limit")
        value = float(data["Realtime Currency Exchange Rate"]["5. Exchange Rate"])
        if not math.isfinite(value) or value <= 0:
            raise ValueError("invalid exchange rate")
        return value

    def _unavailable(self):
        if self._cached is not None:
            return self._cached.model_copy(deep=True, update={"stale": True, "message": self._error})
        raise HTTPException(
            status_code=503,
            detail=self._error,
            headers={"Retry-After": str(max(1, math.ceil(self._retry_at - time.monotonic())))},
        )

    async def get_rates(self) -> ExchangeDto:
        # Both endpoints share this lock/cache; concurrent page loads must not
        # trigger duplicate requests or exceed the provider's burst limit.
        async with self._lock:
            now = time.monotonic()
            if self._cached is not None and now < self._expires_at:
                return self._cached.model_copy(deep=True)
            if now < self._retry_at:
                return self._unavailable()

            if not settings.alpha_vantage_api_key:
                self._error = "Курсы валют недоступны: на сервере не настроен ключ API."
                self._retry_at = time.monotonic() + self.RETRY_DELAY
                return self._unavailable()
            try:
                rates = {}
                for currency in ("USD", "EUR", "CNY"):
                    rates[currency] = await self._fetch_rate(currency)
            except Exception:
                # Never expose upstream responses/URLs, which may contain the key.
                self._error = "Не удалось обновить курсы валют. Повторная попытка будет доступна позже."
                self._retry_at = time.monotonic() + self.RETRY_DELAY
                return self._unavailable()

            # Replace the cache only after all three currencies are available.
            self._cached = ExchangeDto(rates=rates, updated_at=datetime.now(timezone.utc))
            self._expires_at = time.monotonic() + self.CACHE_TTL
            self._retry_at = 0
            return self._cached.model_copy(deep=True)


exchange_service = ExchangeService()
