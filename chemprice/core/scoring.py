from __future__ import annotations
from datetime import date, datetime


def calculate_offer_score(
    relevance: float,
    supplier_trust: float,
    benchmark_alignment: float,
    document_coverage: float,
    price_freshness: float,
    completeness: float,
) -> float:
    return (
        0.25 * relevance
        + 0.20 * supplier_trust
        + 0.15 * benchmark_alignment
        + 0.15 * document_coverage
        + 0.15 * price_freshness
        + 0.10 * completeness
    )


def calculate_benchmark_alignment(
    price: float, benchmark_low: float, benchmark_high: float
) -> float:
    """1.0 if price is within range, smoothly decreases on deviation."""
    if benchmark_low <= price <= benchmark_high:
        return 1.0
    band_width = benchmark_high - benchmark_low
    if band_width <= 0:
        return 1.0 if price == benchmark_low else 0.0
    if price < benchmark_low:
        deviation = (benchmark_low - price) / band_width
    else:
        deviation = (price - benchmark_high) / band_width
    return max(0.0, 1.0 - deviation)


def calculate_price_freshness(quote_date: str | None) -> float:
    """
    1.0 today, 0.5 at 30 days, 0.1 at 90 days, 0.0 if no date or >90 days.
    Accepts ISO date strings: "YYYY-MM-DD".
    """
    if not quote_date:
        return 0.0
    try:
        parsed = datetime.strptime(quote_date, "%Y-%m-%d").date()
    except ValueError:
        return 0.0
    days = (date.today() - parsed).days
    if days < 0:
        return 1.0  # future date — treat as fresh
    if days == 0:
        return 1.0
    if days <= 30:
        # linear 1.0 → 0.5
        return 1.0 - 0.5 * (days / 30)
    if days <= 90:
        # linear 0.5 → 0.1
        return 0.5 - 0.4 * ((days - 30) / 60)
    return 0.0


def calculate_document_coverage(has_coa: bool, has_msds: bool) -> float:
    """COA contributes 0.6, MSDS contributes 0.4."""
    return (0.6 if has_coa else 0.0) + (0.4 if has_msds else 0.0)


def calculate_completeness(offer: dict) -> float:
    """Each of 7 fields present = 1/7."""
    fields = ["price_usd_per_ton", "incoterms", "port", "moq_tons", "packaging", "lead_time_days", "quote_date"]
    present = sum(1 for f in fields if offer.get(f) is not None)
    return present / len(fields)


def should_hard_reject(offer: dict, request_cas: str | None) -> tuple[bool, str]:
    """Return (True, reason) if the offer should be hard-rejected."""
    if request_cas:
        offer_cas = offer.get("cas_number") or offer.get("cas")
        if offer_cas and offer_cas.strip() != request_cas.strip():
            return True, f"CAS mismatch: offer={offer_cas!r}, request={request_cas!r}"

    confidence = offer.get("confidence", 1.0)
    if confidence < 0.15:
        return True, f"Confidence too low: {confidence}"

    if offer.get("price_usd_per_ton") is None and not offer.get("raw_price_text"):
        return True, "No price information"

    return False, ""
