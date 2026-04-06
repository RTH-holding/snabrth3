"""Seed initial products and sources into the database."""

from chemprice.core.db import Database

PRODUCTS = [
    {
        "canonical_name": "Sodium Sulfate Anhydrous",
        "name_cn": "无水硫酸钠",
        "name_ru": "Сульфат натрия безводный",
        "cas_number": "7757-82-6",
        "hs_code": "2833110000",
        "category": "inorganic_salt",
        "synonyms_en": ["Na2SO4", "salt cake", "thenardite"],
        "synonyms_cn": ["元明粉", "芒硝"],
    },
    {
        "canonical_name": "Citric Acid Monohydrate",
        "name_cn": "一水柠檬酸",
        "name_ru": "Лимонная кислота моногидрат",
        "cas_number": "5949-29-1",
        "hs_code": "2918140000",
        "category": "organic_acid",
        "synonyms_en": ["citric acid", "E330"],
        "synonyms_cn": ["柠檬酸"],
    },
    {
        "canonical_name": "Calcium Chloride Dihydrate",
        "name_cn": "二水氯化钙",
        "name_ru": "Хлорид кальция дигидрат",
        "cas_number": "10035-04-8",
        "hs_code": "2827200000",
        "category": "inorganic_salt",
        "synonyms_en": ["CaCl2·2H2O", "calcium chloride flake"],
        "synonyms_cn": ["氯化钙"],
    },
    {
        "canonical_name": "Sodium Hydroxide",
        "name_cn": "氢氧化钠",
        "name_ru": "Гидроксид натрия",
        "cas_number": "1310-73-2",
        "hs_code": "2815110000",
        "category": "inorganic_base",
        "synonyms_en": ["caustic soda", "NaOH", "lye"],
        "synonyms_cn": ["烧碱", "火碱"],
    },
    {
        "canonical_name": "Titanium Dioxide",
        "name_cn": "二氧化钛",
        "name_ru": "Диоксид титана",
        "cas_number": "13463-67-7",
        "hs_code": "3206111000",
        "category": "pigment",
        "synonyms_en": ["TiO2", "titanium white", "rutile"],
        "synonyms_cn": ["钛白粉"],
    },
    {
        "canonical_name": "Polyvinyl Alcohol",
        "name_cn": "聚乙烯醇",
        "name_ru": "Поливиниловый спирт",
        "cas_number": "9002-89-5",
        "hs_code": "3905300000",
        "category": "polymer",
        "synonyms_en": ["PVA", "PVOH"],
        "synonyms_cn": ["PVA"],
    },
    {
        "canonical_name": "Adipic Acid",
        "name_cn": "己二酸",
        "name_ru": "Адипиновая кислота",
        "cas_number": "124-04-9",
        "hs_code": "2917120000",
        "category": "organic_acid",
        "synonyms_en": ["hexanedioic acid", "E355"],
        "synonyms_cn": ["肥酸"],
    },
    {
        "canonical_name": "Sodium Tripolyphosphate",
        "name_cn": "三聚磷酸钠",
        "name_ru": "Триполифосфат натрия",
        "cas_number": "7758-29-4",
        "hs_code": "2835310000",
        "category": "inorganic_salt",
        "synonyms_en": ["STPP", "Na5P3O10"],
        "synonyms_cn": ["磷酸五钠"],
    },
    {
        "canonical_name": "Melamine",
        "name_cn": "三聚氰胺",
        "name_ru": "Меламин",
        "cas_number": "108-78-1",
        "hs_code": "2933610000",
        "category": "organic_compound",
        "synonyms_en": ["cyanuramide", "triaminotriazine"],
        "synonyms_cn": ["蜜胺"],
    },
    {
        "canonical_name": "Zinc Oxide",
        "name_cn": "氧化锌",
        "name_ru": "Оксид цинка",
        "cas_number": "1314-13-2",
        "hs_code": "2817001000",
        "category": "inorganic_compound",
        "synonyms_en": ["ZnO", "zinc white"],
        "synonyms_cn": ["锌白"],
    },
    {
        "canonical_name": "Potassium Carbonate",
        "name_cn": "碳酸钾",
        "name_ru": "Карбонат калия",
        "cas_number": "584-08-7",
        "hs_code": "2836400000",
        "category": "inorganic_salt",
        "synonyms_en": ["K2CO3", "potash", "pearl ash"],
        "synonyms_cn": ["钾�ite"],
    },
    {
        "canonical_name": "Oxalic Acid",
        "name_cn": "草酸",
        "name_ru": "Щавелевая кислота",
        "cas_number": "144-62-7",
        "hs_code": "2917111000",
        "category": "organic_acid",
        "synonyms_en": ["ethanedioic acid"],
        "synonyms_cn": ["乙二酸"],
    },
    {
        "canonical_name": "Pentaerythritol",
        "name_cn": "季戊四醇",
        "name_ru": "Пентаэритритол",
        "cas_number": "115-77-5",
        "hs_code": "2905420000",
        "category": "polyol",
        "synonyms_en": ["penta", "PE"],
        "synonyms_cn": ["季戊四醇"],
    },
    {
        "canonical_name": "Barium Sulfate",
        "name_cn": "硫酸钡",
        "name_ru": "Сульфат бария",
        "cas_number": "7727-43-7",
        "hs_code": "2833270000",
        "category": "inorganic_salt",
        "synonyms_en": ["BaSO4", "barite", "blanc fixe"],
        "synonyms_cn": ["重晶石粉"],
    },
]


def seed_all(db_path: str | None = None):
    kwargs = {"db_path": db_path} if db_path else {}
    db = Database(**kwargs)
    db.init_db()

    # Seed sources
    db.seed_sources()

    # Seed products
    added = 0
    for p in PRODUCTS:
        if not db.get_product_by_cas(p["cas_number"]):
            db.add_product(**p)
            added += 1
    print(f"Seeded {added} products, sources OK")
    db.close()


if __name__ == "__main__":
    seed_all()
