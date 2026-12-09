// One money formatter for every screen. Amounts travel as integers in
// hundredths of the currency's main unit (service/app/money.py) and are
// ALWAYS shown with the currency they were written in: every function here
// takes the currency, so a screen cannot forget it.
import { dateLocale, numberLocale } from "@/lib/i18n/languages";

// Symbols that tell the dollars apart, the same as the server's labels.
const SYMBOL: Record<string, string> = {
  USD: "$", SGD: "S$", AUD: "A$", NZD: "NZ$", CAD: "CA$", MXN: "MX$", BRL: "R$", EUR: "€", GBP: "£", INR: "₹", JPY: "¥",
  NGN: "₦", ZAR: "R", IDR: "Rp", PHP: "₱", MYR: "RM", BDT: "৳",
};
/** The currencies a post can be written in (service/app/money.py). */
export const CURRENCY_CODES = [
  "USD", "EUR", "GBP", "INR", "AED", "SAR", "SGD", "AUD", "NZD", "CAD", "JPY", "CHF", "SEK", "PLN", "BRL", "MXN", "ZAR", "NGN", "KES", "IDR", "PHP", "MYR", "LKR", "BDT", "NPR",
] as const;
const NO_DECIMALS = new Set(["JPY", "IDR"]);

export function currencySymbol(currency: string): string {
  return SYMBOL[currency] ?? currency;
}

function money(value: number, language: string, currency: string, decimals: number): string {
  const digits = new Intl.NumberFormat(currency === "INR" ? "en-IN" : numberLocale(language), {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(Math.abs(value));
  const symbol = SYMBOL[currency] ?? `${currency} `;
  return `${value < 0 ? "-" : ""}${symbol}${digits}`;
}

/** With cents when there are any: "$3,000", "$14.50". */
export function formatPaise(hundredths: number, language: string, currency: string): string {
  return money(hundredths / 100, language, currency, hundredths % 100 === 0 || NO_DECIMALS.has(currency) ? 0 : 2);
}

/** Whole amounts for salaries, budgets and bids: "$18,000". */
export function formatRupees(hundredths: number, language: string, currency: string): string {
  return money(Math.round(hundredths / 100), language, currency, 0);
}

/** "$1,500 – $1,800", or one amount when only one side (or both equal) is known. */
export function formatRupeeRange(min: number | null | undefined, max: number | null | undefined, language: string, currency: string): string | null {
  const lo = min ?? null;
  const hi = max ?? null;
  if (lo === null && hi === null) return null;
  if (lo === null || hi === null || lo === hi) return formatRupees((lo ?? hi) as number, language, currency);
  return `${formatRupees(lo, language, currency)} – ${formatRupees(hi, language, currency)}`;
}

const DEVANAGARI_DIGITS = "०१२३४५६७८९";
const TELUGU_DIGITS = "౦౧౨౩౪౫౬౭౮౯";
const KANNADA_DIGITS = "೦೧೨೩೪೫೬೭೮೯";

/**
 * What a person types or says for an amount → integer paise, or null.
 * [Critique L2] Reads the way people in India write money: "18000",
 * "18,000", "₹18,000.50", "15k", "15 हज़ार", "15 వేలు", "1.5 lakh",
 * "2 लाख", "2 లక్షలు", "1 crore"; Devanagari and Telugu digits too.
 * [2026-10-06] Also Marathi ("15 हजार", "1 कोटी", "दरमहा") and Kannada
 * ("15 ಸಾವಿರ", "2 ಲಕ್ಷ", "1 ಕೋಟಿ", Kannada digits).
 * Decimals are kept (to the paisa). Two numbers ("15-18k", "15000 18000")
 * are ambiguous for a single amount field, so they return null and the
 * field asks for one amount.
 */
export function rupeesToPaise(input: string): number | null {
  let s = input.normalize("NFC").trim().toLowerCase();
  if (!s) return null;
  s = s
    .replace(/[०-९]/g, (d) => String(DEVANAGARI_DIGITS.indexOf(d)))
    .replace(/[౦-౯]/g, (d) => String(TELUGU_DIGITS.indexOf(d)))
    .replace(/[೦-೯]/g, (d) => String(KANNADA_DIGITS.indexOf(d)))
    .replace(/(\d),(?=\d)/g, "$1")
    .replace(/us\$|[sacr]\$|nz\$|ca\$|mx\$|\$|€|£|¥|₦|₱|\b(?:usd|eur|gbp|aed|sgd|aud|nzd|cad|jpy|chf|sek|pln|brl|mxn|zar|ngn|kes|idr|php|myr|sar|lkr|bdt|npr)\b|₹|\brs\.?|\binr\b|rupees?|रुपये|रुपए|रु\.?|రూపాయలు|రూ\.?|ರೂಪಾಯಿಗಳು|ರೂಪಾಯಿ|ರೂ\.?/g, " ");
  const nums = s.match(/\d+(?:\.\d+)?/g);
  if (!nums || nums.length !== 1) return null;
  let value = parseFloat(nums[0]);
  const rest = s.slice(s.indexOf(nums[0]) + nums[0].length).trim();
  if (/^(k\b|thousand|हज|వేల|వేలు|వెయ్య|ಸಾವಿರ)/.test(rest)) value *= 1_000;
  else if (/^(l\b|lakh|lac|लाख|లక్ష|ಲಕ್ಷ)/.test(rest)) value *= 100_000;
  else if (/^(cr\b|crore|करोड|కోటి|కోట్ల|कोटी|ಕೋಟಿ)/.test(rest)) value *= 10_000_000;
  else if (/^(\/|per\b|a\b|an\b|प्रति|ప్రతి|महीना|माह|నెల|दरमहा|महिना|दर|ಪ್ರತಿ|ತಿಂಗಳ)/.test(rest) || !rest) {
    // "/month", "per hour", "a day": the unit belongs to the field, not the amount
  } else if (/^[a-zऀ-౿ಀ-೿]/.test(rest)) {
    return null;
  }
  if (!Number.isFinite(value) || value < 0) return null;
  return Math.round(value * 100);
}

/** Integer paise → the whole-rupee string an input shows ("" for null). */
export function paiseToRupeeInput(paise: number | null | undefined): string {
  return paise === null || paise === undefined ? "" : String(Math.round(paise / 100));
}

/** Indian day-month-year order: "28 Sept 2026" / "28 सित॰ 2026". */
export function formatDateIN(iso: string, language: string, withYear = true): string {
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  return d.toLocaleDateString(dateLocale(language), { day: "numeric", month: "short", ...(withYear ? { year: "numeric" } : {}) });
}
