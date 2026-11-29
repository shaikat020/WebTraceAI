from __future__ import annotations

import time
from typing import Optional
import httpx
from pydantic import BaseModel


class CurrencyRatesResponse(BaseModel):
    base: str
    updated_at: str
    provider: str = "open.er-api.com"
    rates: dict[str, float]


class CurrencyConvertResponse(BaseModel):
    amount: float
    from_currency: str
    to_currency: str
    rate: float
    converted_amount: float
    updated_at: str
    provider: str = "open.er-api.com"


class CurrencyService:
    """Fetches and caches public exchange rates from ExchangeRate-API (no key required)."""

    BASE_URL = "https://open.er-api.com/v6/latest"

    def __init__(self, ttl_seconds: int = 3600, timeout_seconds: float = 10.0):
        self.ttl_seconds = ttl_seconds
        self.timeout_seconds = timeout_seconds
        self._cache: dict[str, tuple[float, CurrencyRatesResponse]] = {}

    async def get_rates(self, base: str = "USD") -> CurrencyRatesResponse:
        code = base.strip().upper()
        if not code.isalpha() or len(code) != 3:
            raise ValueError(f"Invalid 3-letter currency code: '{base}'")

        now = time.monotonic()
        cached = self._cache.get(code)
        if cached is not None:
            fetched_at, data = cached
            if now - fetched_at < self.ttl_seconds:
                return data

        url = f"{self.BASE_URL}/{code}"
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(url)
            response.raise_for_status()
            payload = response.json()

        if payload.get("result") != "success" or "rates" not in payload:
            raise RuntimeError(f"Exchange rate API returned an unexpected response for {code}.")

        rates = {k.upper(): float(v) for k, v in payload["rates"].items()}
        data = CurrencyRatesResponse(
            base=code,
            updated_at=payload.get("time_last_update_utc", ""),
            rates=rates,
        )
        self._cache[code] = (now, data)
        return data

    async def convert(
        self,
        amount: float,
        from_currency: str,
        to_currency: str,
    ) -> CurrencyConvertResponse:
        src = from_currency.strip().upper()
        dst = to_currency.strip().upper()
        rates_data = await self.get_rates(src)
        rate: Optional[float] = rates_data.rates.get(dst)
        if rate is None:
            raise ValueError(f"Target currency '{dst}' is not supported.")

        return CurrencyConvertResponse(
            amount=amount,
            from_currency=src,
            to_currency=dst,
            rate=rate,
            converted_amount=round(amount * rate, 2),
            updated_at=rates_data.updated_at,
        )
