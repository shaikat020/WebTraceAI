from fastapi import APIRouter, HTTPException, Query

from app.services.currency import (
    CurrencyConvertResponse,
    CurrencyRatesResponse,
    CurrencyService,
)

router = APIRouter(prefix="/api/currency", tags=["currency"])
_currency_service = CurrencyService()


@router.get("/rates", response_model=CurrencyRatesResponse)
async def get_currency_rates(
    base: str = Query(default="USD", min_length=3, max_length=3),
) -> CurrencyRatesResponse:
    """Return cached live exchange rates for 160+ world currencies."""
    try:
        return await _currency_service.get_rates(base=base)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch currency rates: {exc}") from exc


@router.get("/convert", response_model=CurrencyConvertResponse)
async def convert_currency(
    amount: float = Query(..., ge=0),
    from_currency: str = Query(default="USD", min_length=3, max_length=3),
    to_currency: str = Query(default="BDT", min_length=3, max_length=3),
) -> CurrencyConvertResponse:
    """Convert an amount from one currency to another using live public exchange rates."""
    try:
        return await _currency_service.convert(
            amount=amount,
            from_currency=from_currency,
            to_currency=to_currency,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Currency conversion failed: {exc}") from exc
