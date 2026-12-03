/**
 * Money as the app shows it: Australian dollars, written the Australian way ("$1,234.50"). Every price in the app is in
 * AUD: what you type in, and the market prices fetched for you (PriceCharting's US prices are converted, eBay is eBay
 * Australia).
 */

const CENTS = new Intl.NumberFormat('en-AU', {
  style: 'currency', currency: 'AUD', currencyDisplay: 'narrowSymbol', minimumFractionDigits: 2, maximumFractionDigits: 2,
})
const WHOLE = new Intl.NumberFormat('en-AU', {
  style: 'currency', currency: 'AUD', currencyDisplay: 'narrowSymbol', minimumFractionDigits: 0, maximumFractionDigits: 0,
})

/** The currency symbol, for labels and input prefixes. */
export const CURRENCY_SYMBOL = '$'

function toNumber(value) {
  if (value === null || value === undefined || value === '') return null
  const n = Number(typeof value === 'string' ? value.replace(',', '.') : value)
  return Number.isFinite(n) ? n : null
}

/** "$1,234.50" ("$1,235" with whole: true); `empty` for no amount. */
export function money(value, { whole = false, empty = '$0.00' } = {}) {
  const n = toNumber(value)
  if (n === null) return empty
  return (whole ? WHOLE : CENTS).format(n)
}

/** "+$12.00" / "-$12.00": a gain or loss. */
export function signedMoney(value, options = {}) {
  const n = toNumber(value) ?? 0
  return `${n > 0 ? '+' : ''}${money(n, options)}`
}
