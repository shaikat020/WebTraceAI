import asyncio
from fastapi.testclient import TestClient

from app.main import app
from app.services.currency import CurrencyRatesResponse, CurrencyService


def test_currency_service_convert_with_cache():
    service = CurrencyService()
    service._cache["USD"] = (
        10**12,
        CurrencyRatesResponse(
            base="USD",
            updated_at="2026-11-29",
            rates={"USD": 1.0, "BDT": 125.0, "EUR": 0.9},
        ),
    )
    res = asyncio.run(service.convert(20.0, "USD", "BDT"))
    assert res.converted_amount == 2500.0
    assert res.rate == 125.0


def test_live_currency_rates_endpoint():
    with TestClient(app) as client:
        resp = client.get("/api/currency/rates?base=USD")
        assert resp.status_code == 200
        data = resp.json()
        assert data["base"] == "USD"
        assert "BDT" in data["rates"]
        assert "EUR" in data["rates"]

        conv = client.get("/api/currency/convert?amount=10&from_currency=USD&to_currency=BDT")
        assert conv.status_code == 200
        cdata = conv.json()
        assert cdata["to_currency"] == "BDT"
        assert cdata["converted_amount"] > 0
