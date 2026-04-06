"""Автоматическое добавление продуктов из результатов нормализатора."""
import logging

from chemprice.core.db import Database

logger = logging.getLogger(__name__)


def auto_add_product(db: Database, normalized_profile: dict) -> int | None:
    """
    Если нормализатор нашёл продукт которого нет в справочнике — добавить.

    Проверяет:
    1. Есть ли CAS в products? Если да — не добавлять.
    2. Есть ли canonical_name? Если да — не добавлять.
    3. Если нет — создать запись с данными от нормализатора.

    Returns: product_id если добавлен, None если уже был.
    """
    payload = normalized_profile.get("payload", normalized_profile)
    cas = payload.get("cas_number")
    name = payload.get("canonical_name")

    if not name:
        return None

    # Проверить по CAS
    if cas:
        existing = db.get_product_by_cas(cas)
        if existing:
            return None

    # Проверить по имени
    existing = db.get_product_by_name(name)
    if existing:
        return None

    # Добавить
    product_id = db.add_product(
        canonical_name=name,
        name_cn=payload.get("synonyms_cn", [""])[0] if payload.get("synonyms_cn") else payload.get("name_cn"),
        name_ru=payload.get("name_ru"),
        cas_number=cas,
        category=payload.get("category"),
        synonyms_en=payload.get("synonyms_en", []),
        synonyms_cn=payload.get("synonyms_cn", []),
    )
    logger.info(f"Auto-added product: {name} (CAS: {cas}) -> id={product_id}")
    return product_id
