from __future__ import annotations


_EUR_USD_RATE = 1.08  # fallback EUR -> USD
_LB_TO_TON = 0.000453592  # 1 lb in metric tons


class CurrencyConverter:
    DEFAULT_RATE = 0.138  # CNY -> USD

    def __init__(self, cny_usd_rate: float | None = None):
        self.cny_usd_rate = cny_usd_rate or self.DEFAULT_RATE

    def cny_to_usd(self, amount_cny: float) -> float:
        return amount_cny * self.cny_usd_rate

    def usd_to_cny(self, amount_usd: float) -> float:
        return amount_usd / self.cny_usd_rate

    def convert_price_per_kg_to_ton(self, price_per_kg: float) -> float:
        return price_per_kg * 1000

    def convert_price_per_ton_to_kg(self, price_per_ton: float) -> float:
        return price_per_ton / 1000

    def normalize_price_to_usd_per_ton(
        self, price: float, currency: str, unit: str
    ) -> float:
        """
        Normalize any price to USD per metric ton.

        currency: "CNY" | "USD" | "EUR"
        unit:     "kg"  | "ton" | "mt" | "lb"
        """
        currency = currency.upper().strip()
        unit = unit.lower().strip()

        # Step 1: convert to USD
        if currency == "CNY":
            price_usd = self.cny_to_usd(price)
        elif currency == "USD":
            price_usd = price
        elif currency == "EUR":
            price_usd = price * _EUR_USD_RATE
        else:
            raise ValueError(f"Unsupported currency: {currency!r}")

        # Step 2: convert to per metric ton
        if unit in ("ton", "mt"):
            price_usd_per_ton = price_usd
        elif unit == "kg":
            price_usd_per_ton = self.convert_price_per_kg_to_ton(price_usd)
        elif unit == "lb":
            price_usd_per_ton = price_usd / _LB_TO_TON
        else:
            raise ValueError(f"Unsupported unit: {unit!r}")

        return price_usd_per_ton
