import { useCallback, useEffect, useMemo, useState } from "react";
import { getCurrencyRates } from "../services/api";
import { POPULAR_CURRENCIES } from "../utils/currencyFormat";

const STORAGE_KEY = "webtrace-currency";

function getSavedCurrency() {
  try {
    return window.localStorage.getItem(STORAGE_KEY) || "OFF";
  } catch {
    return "OFF";
  }
}

export function useCurrency() {
  const [targetCurrency, setTargetCurrencyState] = useState(getSavedCurrency);
  const [rates, setRates] = useState(null);
  const [updatedAt, setUpdatedAt] = useState("");
  const [ratesError, setRatesError] = useState("");
  const [loadingRates, setLoadingRates] = useState(true);

  useEffect(() => {
    let active = true;
    let retryTimer = null;

    async function load(attempt = 0) {
      if (attempt === 0) setLoadingRates(true);
      try {
        const data = await getCurrencyRates("USD");
        if (!active) return;
        setRates(data.rates || null);
        setUpdatedAt(data.updated_at || "");
        setRatesError("");
        setLoadingRates(false);
      } catch {
        if (!active) return;
        if (attempt < 2) {
          const delayMs = attempt === 0 ? 6000 : 15000;
          retryTimer = setTimeout(() => load(attempt + 1), delayMs);
        } else {
          setRatesError("Live exchange rates temporarily unavailable.");
          setLoadingRates(false);
        }
      }
    }
    load(0);
    return () => {
      active = false;
      if (retryTimer) clearTimeout(retryTimer);
    };
  }, []);

  const setTargetCurrency = useCallback((code) => {
    setTargetCurrencyState(code);
    try {
      window.localStorage.setItem(STORAGE_KEY, code);
    } catch {
      // Ignore storage failures
    }
  }, []);

  const availableCodes = useMemo(() => {
    if (!rates) return POPULAR_CURRENCIES.map((c) => c.code);
    const popularSet = new Set(POPULAR_CURRENCIES.map((c) => c.code));
    const others = Object.keys(rates)
      .filter((code) => !popularSet.has(code))
      .sort();
    return [...POPULAR_CURRENCIES.map((c) => c.code), ...others];
  }, [rates]);

  return {
    targetCurrency,
    setTargetCurrency,
    rates,
    updatedAt,
    ratesError,
    loadingRates,
    availableCodes,
  };
}
