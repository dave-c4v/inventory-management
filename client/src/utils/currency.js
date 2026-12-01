// Currency conversion utility
// USD to JPY exchange rate (approximate)
const USD_TO_JPY = 150;

export function formatCurrency(amount, currency = "USD") {
  if (currency === "JPY") {
    const yenAmount = Math.round(amount * USD_TO_JPY);
    return `¥${yenAmount.toLocaleString("ja-JP")}`;
  }
  // Default USD
  return `$${amount.toLocaleString("en-US", { maximumFractionDigits: 0 })}`;
}

export function formatCurrencyWithDecimals(
  amount,
  currency = "USD",
  decimals = 0,
) {
  if (currency === "JPY") {
    const yenAmount = Math.round(amount * USD_TO_JPY);
    return `¥${yenAmount.toLocaleString("ja-JP")}`;
  }
  // Default USD
  return `$${amount.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`;
}

export function convertAmount(amount, currency = "USD") {
  if (currency === "JPY") {
    return Math.round(amount * USD_TO_JPY);
  }
  return amount;
}

// Conversion boundary helpers. All stored/server amounts are USD; these convert
// to/from the active display currency so USD_TO_JPY stays the single rate source.
export function fromUSD(amount, currency = "USD") {
  return currency === "JPY" ? Math.round(amount * USD_TO_JPY) : amount;
}

export function toUSD(amount, currency = "USD") {
  // No rounding: the USD unit price is multiplied by quantity, so any rounding
  // here compounds (e.g. ¥1000 x 1000 units would total ¥1,000,005).
  return currency === "JPY" ? amount / USD_TO_JPY : amount;
}
