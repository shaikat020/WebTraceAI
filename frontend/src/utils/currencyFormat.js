export const POPULAR_CURRENCIES = [
  { code: "USD", label: "USD — US Dollar ($)" },
  { code: "BDT", label: "BDT — Bangladeshi Taka (৳)" },
  { code: "EUR", label: "EUR — Euro (€)" },
  { code: "GBP", label: "GBP — British Pound (£)" },
  { code: "INR", label: "INR — Indian Rupee (₹)" },
  { code: "PKR", label: "PKR — Pakistani Rupee (₨)" },
  { code: "CAD", label: "CAD — Canadian Dollar (C$)" },
  { code: "AUD", label: "AUD — Australian Dollar (A$)" },
  { code: "JPY", label: "JPY — Japanese Yen (¥)" },
  { code: "AED", label: "AED — UAE Dirham" },
  { code: "SAR", label: "SAR — Saudi Riyal" },
  { code: "SGD", label: "SGD — Singapore Dollar" },
  { code: "MYR", label: "MYR — Malaysian Ringgit" },
];

const SYMBOL_TO_CODE = {
  $: "USD",
  "€": "EUR",
  "£": "GBP",
  "₹": "INR",
  "৳": "BDT",
  "¥": "JPY",
};

const PRICE_REGEX =
  /((?:US\$|\$|€|£|₹|৳|¥)\s?\d{1,3}(?:,\d{3})*(?:\.\d+)?|\b(?:USD|EUR|GBP|INR|BDT|PKR|CAD|AUD|JPY|AED|SAR|SGD|MYR)\s+\d{1,3}(?:,\d{3})*(?:\.\d+)?)/gi;

export function convertAmount(amount, fromCode, toCode, rates) {
  if (!rates || !fromCode || !toCode) return null;
  const fromRate = rates[fromCode.toUpperCase()];
  const toRate = rates[toCode.toUpperCase()];
  if (!fromRate || !toRate) return null;
  return (amount / fromRate) * toRate;
}

export function formatCurrencyAmount(value, currencyCode) {
  try {
    return new Intl.NumberFormat(undefined, {
      style: "currency",
      currency: currencyCode,
      maximumFractionDigits: value >= 100 ? 0 : 2,
    }).format(value);
  } catch {
    return `${currencyCode} ${value.toFixed(2)}`;
  }
}

export function parsePriceToken(token) {
  const trimmed = token.trim();
  if (trimmed.toUpperCase().startsWith("US$")) {
    const num = Number(trimmed.slice(3).replace(/,/g, "").trim());
    return Number.isFinite(num) ? { amount: num, currency: "USD" } : null;
  }

  const firstChar = trimmed[0];
  if (SYMBOL_TO_CODE[firstChar]) {
    const num = Number(trimmed.slice(1).replace(/,/g, "").trim());
    return Number.isFinite(num) ? { amount: num, currency: SYMBOL_TO_CODE[firstChar] } : null;
  }

  const codeMatch = trimmed.match(/^([A-Z]{3})\s+([\d,]+(?:\.\d+)?)$/i);
  if (codeMatch) {
    const num = Number(codeMatch[2].replace(/,/g, ""));
    return Number.isFinite(num)
      ? { amount: num, currency: codeMatch[1].toUpperCase() }
      : null;
  }
  return null;
}

export function splitTextWithPrices(text) {
  if (!text) return [{ type: "text", value: "" }];
  const segments = [];
  let lastIndex = 0;

  for (const match of text.matchAll(PRICE_REGEX)) {
    const idx = match.index ?? 0;
    if (idx > lastIndex) {
      segments.push({ type: "text", value: text.slice(lastIndex, idx) });
    }
    const raw = match[0];
    const parsed = parsePriceToken(raw);
    if (parsed) {
      segments.push({ type: "price", raw, ...parsed });
    } else {
      segments.push({ type: "text", value: raw });
    }
    lastIndex = idx + raw.length;
  }

  if (lastIndex < text.length) {
    segments.push({ type: "text", value: text.slice(lastIndex) });
  }
  return segments;
}
