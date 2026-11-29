import { useState } from "react";
import { ArrowLeftRight, ChevronDown, ChevronUp, Coins } from "lucide-react";
import {
  POPULAR_CURRENCIES,
  convertAmount,
  formatCurrencyAmount,
} from "../utils/currencyFormat";

const POPULAR_LABEL_MAP = Object.fromEntries(
  POPULAR_CURRENCIES.map((c) => [c.code, c.label])
);

export default function CurrencyConverterBar({
  targetCurrency,
  onChangeTargetCurrency,
  rates,
  updatedAt,
  ratesError,
  availableCodes,
}) {
  const [showCalculator, setShowCalculator] = useState(false);
  const [amount, setAmount] = useState("20");
  const [fromCode, setFromCode] = useState("USD");
  const [toCode, setToCode] = useState(
    targetCurrency !== "OFF" ? targetCurrency : "BDT"
  );

  const numericAmount = Number(amount);
  const converted =
    Number.isFinite(numericAmount) && numericAmount >= 0
      ? convertAmount(numericAmount, fromCode, toCode, rates)
      : null;

  const handleSwap = () => {
    setFromCode(toCode);
    setToCode(fromCode);
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white px-4 py-3 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 text-xs">
          <span className="inline-flex items-center gap-1.5 font-semibold text-slate-700 dark:text-slate-200">
            <Coins className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            Local Currency Overlay
          </span>

          <select
            aria-label="Select local currency"
            value={targetCurrency}
            onChange={(e) => {
              const val = e.target.value;
              onChangeTargetCurrency(val);
              if (val !== "OFF") setToCode(val);
            }}
            className="rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          >
            <option value="OFF">Original prices only</option>
            {availableCodes.map((code) => (
              <option key={code} value={code}>
                {POPULAR_LABEL_MAP[code] || code}
              </option>
            ))}
          </select>

          {targetCurrency !== "OFF" && rates && (
            <span className="text-[11px] text-emerald-700 dark:text-emerald-400">
              Showing live {targetCurrency} equivalents next to detected prices
            </span>
          )}
          {ratesError && (
            <span className="text-[11px] text-amber-600 dark:text-amber-400">{ratesError}</span>
          )}
        </div>

        <button
          type="button"
          onClick={() => setShowCalculator((prev) => !prev)}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
        >
          Quick Converter
          {showCalculator ? (
            <ChevronUp className="h-3.5 w-3.5" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" />
          )}
        </button>
      </div>

      {showCalculator && (
        <div className="mt-3 flex flex-wrap items-center gap-2.5 border-t border-slate-100 pt-3 text-xs dark:border-slate-800">
          <input
            type="number"
            min="0"
            step="any"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            aria-label="Amount to convert"
            className="w-28 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          />

          <select
            aria-label="Source currency"
            value={fromCode}
            onChange={(e) => setFromCode(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          >
            {availableCodes.map((code) => (
              <option key={code} value={code}>
                {code}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={handleSwap}
            aria-label="Swap currencies"
            className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            <ArrowLeftRight className="h-3.5 w-3.5" />
          </button>

          <select
            aria-label="Target currency"
            value={toCode}
            onChange={(e) => setToCode(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-800 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          >
            {availableCodes.map((code) => (
              <option key={code} value={code}>
                {code}
              </option>
            ))}
          </select>

          <div className="flex flex-1 items-center justify-between gap-2 rounded-lg bg-indigo-50/80 px-3 py-1.5 dark:bg-indigo-950/40">
            <span className="font-semibold text-indigo-900 dark:text-indigo-200">
              {converted !== null
                ? `= ${formatCurrencyAmount(converted, toCode)}`
                : "Rates unavailable"}
            </span>
            {updatedAt && (
              <span className="hidden text-[10px] text-slate-500 dark:text-slate-400 sm:inline">
                open.er-api.com
              </span>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
