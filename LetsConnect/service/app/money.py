# One place that knows currencies. Every amount in the database is an integer
# in HUNDREDTHS of the currency's main unit (the `*_paise` columns keep their
# name from the shared core), for every currency: 5000 yen is stored as 500000.
# That keeps arithmetic uniform; only a payment gateway converts to the
# currency's real minor unit, through gateway_amount().
# Amounts in different currencies are never compared or added.
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Currency:
    code: str
    symbol: str
    decimals: int = 2
    indian_grouping: bool = False
    # Round figures used for the "well paid" rows on Discover, in main units.
    monthly_floor: int = 3000
    project_floor: int = 500


CURRENCIES: dict[str, Currency] = {c.code: c for c in (
    Currency("USD", "$"),
    Currency("EUR", "€"),
    Currency("GBP", "£", monthly_floor=2500, project_floor=400),
    Currency("INR", "₹", indian_grouping=True, monthly_floor=20000, project_floor=10000),
    Currency("AED", "AED ", monthly_floor=6000, project_floor=1500),
    Currency("SAR", "SAR ", monthly_floor=6000, project_floor=1500),
    Currency("SGD", "S$", monthly_floor=3500, project_floor=600),
    Currency("AUD", "A$", monthly_floor=4500, project_floor=700),
    Currency("NZD", "NZ$", monthly_floor=4500, project_floor=700),
    Currency("CAD", "CA$", monthly_floor=4000, project_floor=600),
    Currency("JPY", "¥", decimals=0, monthly_floor=250000, project_floor=50000),
    Currency("CHF", "CHF ", monthly_floor=4500, project_floor=500),
    Currency("SEK", "SEK ", monthly_floor=30000, project_floor=5000),
    Currency("PLN", "PLN ", monthly_floor=6000, project_floor=1500),
    Currency("BRL", "R$", monthly_floor=3000, project_floor=1000),
    Currency("MXN", "MX$", monthly_floor=15000, project_floor=5000),
    Currency("ZAR", "R", monthly_floor=15000, project_floor=5000),
    Currency("NGN", "₦", monthly_floor=200000, project_floor=100000),
    Currency("KES", "KES ", monthly_floor=50000, project_floor=20000),
    Currency("IDR", "Rp", decimals=0, monthly_floor=6000000, project_floor=2000000),
    Currency("PHP", "₱", monthly_floor=25000, project_floor=10000),
    Currency("MYR", "RM", monthly_floor=3500, project_floor=1000),
    Currency("LKR", "LKR ", monthly_floor=100000, project_floor=30000),
    Currency("BDT", "৳", monthly_floor=30000, project_floor=10000),
    Currency("NPR", "NPR ", monthly_floor=35000, project_floor=10000),
)}
DEFAULT_CURRENCY = "USD"

# ISO country -> its currency, for the countries sign-up offers. Countries
# whose currency is not in the table above are offered with US dollars.
COUNTRY_CURRENCY: dict[str, str] = {
    "US": "USD", "GB": "GBP", "IN": "INR", "AE": "AED", "SA": "SAR", "SG": "SGD", "AU": "AUD", "NZ": "NZD",
    "CA": "CAD", "JP": "JPY", "CH": "CHF", "SE": "SEK", "PL": "PLN", "BR": "BRL", "MX": "MXN", "ZA": "ZAR",
    "NG": "NGN", "KE": "KES", "ID": "IDR", "PH": "PHP", "MY": "MYR", "LK": "LKR", "BD": "BDT", "NP": "NPR",
    "DE": "EUR", "FR": "EUR", "ES": "EUR", "IT": "EUR", "NL": "EUR", "IE": "EUR", "PT": "EUR", "BE": "EUR",
    "AT": "EUR", "FI": "EUR", "GR": "EUR",
}


def known_currency(code: str | None) -> str | None:
    c = (code or "").strip().upper()
    return c if c in CURRENCIES else None


def currency_for_country(country: str | None) -> str:
    return COUNTRY_CURRENCY.get((country or "").upper(), DEFAULT_CURRENCY)


def _group(digits: str, indian: bool) -> str:
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    size = 2 if indian else 3
    parts: list[str] = []
    while head:
        parts.insert(0, head[-size:])
        head = head[:-size]
    return ",".join(parts) + "," + tail


def format_money(hundredths: int, currency: str) -> str:
    """"$1,250", "₹1,50,000", "¥250,000"; the fraction only when it is not zero."""
    c = CURRENCIES.get(currency) or Currency(currency, f"{currency} ")
    value = abs(int(hundredths))
    if c.decimals == 0:
        whole, rest = (value + 50) // 100, 0
    else:
        whole, rest = divmod(value, 100)
    text = c.symbol + _group(str(whole), c.indian_grouping) + (f".{rest:02d}" if rest else "")
    return f"-{text}" if hundredths < 0 else text


def gateway_amount(hundredths: int, currency: str) -> int:
    """The integer a payment gateway expects: cents for USD, whole yen for JPY."""
    c = CURRENCIES.get(currency)
    return int(hundredths) // 100 if c is not None and c.decimals == 0 else int(hundredths)
