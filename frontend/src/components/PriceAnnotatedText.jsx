import {
  convertAmount,
  formatCurrencyAmount,
  splitTextWithPrices,
} from "../utils/currencyFormat";

export default function PriceAnnotatedText({ text, targetCurrency, rates }) {
  if (!text) return null;
  if (!targetCurrency || targetCurrency === "OFF" || !rates) {
    return text;
  }

  const segments = splitTextWithPrices(text);
  return segments.map((seg, idx) => {
    if (seg.type !== "price") {
      return <span key={idx}>{seg.value}</span>;
    }

    if (seg.currency === targetCurrency) {
      return <span key={idx}>{seg.raw}</span>;
    }

    const converted = convertAmount(seg.amount, seg.currency, targetCurrency, rates);
    if (converted === null) {
      return <span key={idx}>{seg.raw}</span>;
    }

    return (
      <span key={idx}>
        {seg.raw}
        <span className="ml-1 inline-flex items-center rounded bg-emerald-50 px-1.5 py-0.5 text-[11px] font-medium text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
          (~{formatCurrencyAmount(converted, targetCurrency)})
        </span>
      </span>
    );
  });
}
