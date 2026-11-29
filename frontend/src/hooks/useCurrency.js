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
    async function load() {
      setLoadingRates(true);
      try {
        const data = await getCurrencyRates("USD");
        if (!active) return;
        setRates(data.rates || null);
        setUpdatedAt(data.updated_at || "");
        setRatesError("");
      } catch {
        if (!active) return;
        setRatesError("Live exchange rates temporarily unavailable.");
      } finally {
        if (active) setLoadingRates(false);
      }
    }
    load();
    return () => {
      active = false;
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
