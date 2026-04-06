"""Форматирование Telegram-отчётов из результатов pipeline."""
from __future__ import annotations


def format_telegram_report(
    analyst_output: dict,
    request_id: int = None,
    duration_minutes: float = None,
) -> str:
    """
    Форматирует результат аналитика в Telegram-сообщение.

    Если analyst_output["payload"]["telegram_report"] существует — возвращает его.
    Иначе собирает отчёт из структурированных данных payload.
    """
    payload = analyst_output.get("payload", {})

    if payload.get("telegram_report"):
        return payload["telegram_report"]

    confidence = analyst_output.get("confidence", 0.0)
    product_name = payload.get("product_name") or payload.get("canonical_name") or "—"
    cas = payload.get("cas_number") or "—"
    duration_str = f"{duration_minutes:.1f}" if duration_minutes is not None else "—"

    lines: list[str] = []

    # Header
    lines.append(f"📊 Результат: {product_name}")
    lines.append(f"CAS: {cas} | 🕐 {duration_str} мин | Confidence: {confidence:.0%}")
    lines.append("")

    # Benchmark
    benchmark = payload.get("benchmark") or {}
    if benchmark:
        b_low = benchmark.get("price_usd_per_ton") or benchmark.get("low")
        b_high = benchmark.get("high")
        trend = benchmark.get("trend_30d") or ""
        if b_low and b_high:
            lines.append(f"📈 Бенчмарк: ${b_low:.0f}-{b_high:.0f}/т ({trend})")
        elif b_low:
            lines.append(f"📈 Бенчмарк: ${b_low:.0f}/т ({trend})")
        lines.append("")

    # Manufacturers
    manufacturers = payload.get("manufacturers_shortlist") or []
    if manufacturers:
        lines.append("🏭 ПРОИЗВОДИТЕЛИ:")
        for offer in manufacturers:
            lines.extend(_format_offer_lines(offer))
        lines.append("")

    # Traders
    traders = payload.get("traders_shortlist") or []
    if traders:
        lines.append("🔄 ТРЕЙДЕРЫ:")
        for offer in traders:
            lines.extend(_format_offer_lines(offer))
        lines.append("")

    # Price band
    price_band = payload.get("price_band") or {}
    if price_band:
        low = price_band.get("low")
        high = price_band.get("high")
        working = price_band.get("working")
        parts = []
        if low and high:
            parts.append(f"${low:.0f}-${high:.0f}/т")
        if working:
            parts.append(f"Рабочая: ${working:.0f}")
        if parts:
            lines.append("📋 Диапазон: " + " | ".join(parts))

    # Recommendation
    recommendation = payload.get("recommendation") or ""
    if recommendation:
        lines.append(f"💡 Рекомендация: {recommendation}")

    # Warnings
    warnings = payload.get("warnings") or []
    for w in warnings:
        lines.append(f"⚠️ {w}")

    lines.append("")

    # Rate button
    if request_id is not None:
        lines.append(f"🔔 Оценить: /rate {request_id}")

    return "\n".join(lines)


def _format_offer_lines(offer: dict) -> list[str]:
    rank = offer.get("rank", 0)
    name = offer.get("supplier_name") or "—"
    price = offer.get("price_usd_per_ton")
    incoterms = offer.get("incoterms") or ""
    port = offer.get("port") or ""
    moq = offer.get("moq_tons")
    has_coa = offer.get("has_coa", False)
    has_msds = offer.get("has_msds", False)
    trust = offer.get("trust_score", 0.0)

    price_str = f"${price:.0f}/т" if price is not None else "—"
    terms_str = " ".join(filter(None, [incoterms, port]))
    moq_str = f"MOQ: {moq:.0f}т" if moq is not None else ""

    main_parts = [price_str]
    if terms_str:
        main_parts.append(terms_str)
    if moq_str:
        main_parts.append(f"| {moq_str}")

    doc_line = f"📄 COA: {_bool_to_emoji(has_coa)} MSDS: {_bool_to_emoji(has_msds)} | Trust: {_trust_to_stars(trust)}"

    return [
        f"{_number_emoji(rank)} {name}",
        f"   💰 {' '.join(main_parts)}",
        f"   {doc_line}",
    ]


def format_status_message(request_id: int, status: str, current_agent: str = None) -> str:
    """Форматирует статус выполнения запроса."""
    lines = [f"🔍 Запрос #{request_id}: {status}"]
    if current_agent:
        lines.append(f"Текущий этап: {current_agent}")
    return "\n".join(lines)


def format_error_message(error: str, request_id: int = None) -> str:
    """Форматирует сообщение об ошибке."""
    if request_id is not None:
        return f"❌ Ошибка (запрос #{request_id}): {error}"
    return f"❌ Ошибка: {error}"


def _trust_to_stars(trust_score: float) -> str:
    return f"{trust_score * 5:.1f}/5"


def _bool_to_emoji(val: bool) -> str:
    return "✅" if val else "❌"


def _number_emoji(n: int) -> str:
    emojis = {1: "1️⃣", 2: "2️⃣", 3: "3️⃣", 4: "4️⃣", 5: "5️⃣", 6: "6️⃣", 7: "7️⃣"}
    return emojis.get(n, f"{n}.")
