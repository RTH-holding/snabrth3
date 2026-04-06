import json
import sqlite3
from contextlib import contextmanager


class Database:
    def __init__(self, db_path: str = "chemprice/data/chemprice.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")

    @contextmanager
    def transaction(self):
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def init_db(self):
        with self.transaction() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS products (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    canonical_name TEXT NOT NULL,
                    name_cn TEXT,
                    name_ru TEXT,
                    cas_number TEXT UNIQUE,
                    hs_code TEXT,
                    category TEXT,
                    common_grades TEXT,
                    typical_price_range_low REAL,
                    typical_price_range_high REAL,
                    synonyms_en TEXT,
                    synonyms_cn TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS search_strategies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_category TEXT,
                    strategy_name TEXT,
                    version INTEGER DEFAULT 1,
                    config TEXT,
                    times_used INTEGER DEFAULT 0,
                    avg_score REAL DEFAULT 0,
                    is_active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS search_requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    product_name TEXT NOT NULL,
                    product_name_cn TEXT,
                    cas_number TEXT,
                    grade TEXT,
                    quantity_tons REAL,
                    delivery_terms TEXT,
                    packaging TEXT,
                    status TEXT DEFAULT 'pending',
                    strategy_id INTEGER REFERENCES search_strategies(id),
                    normalized_profile TEXT,
                    completed_at DATETIME,
                    telegram_chat_id INTEGER,
                    telegram_user_id INTEGER
                );

                CREATE TABLE IF NOT EXISTS sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    domain TEXT NOT NULL,
                    source_type TEXT,
                    reliability_score REAL DEFAULT 0.5,
                    total_offers INTEGER DEFAULT 0,
                    useful_offers INTEGER DEFAULT 0,
                    last_used DATETIME,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS suppliers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name_en TEXT NOT NULL,
                    name_cn TEXT,
                    supplier_type TEXT CHECK(supplier_type IN ('manufacturer','trader','distributor','mixed','unknown')),
                    manufacturer_score REAL DEFAULT 0,
                    trust_score REAL DEFAULT 0.5,
                    country TEXT DEFAULT 'CN',
                    province TEXT,
                    city TEXT,
                    website TEXT,
                    platform_urls TEXT,
                    contacts TEXT,
                    certifications TEXT,
                    specialization TEXT,
                    evidence TEXT,
                    total_offers INTEGER DEFAULT 0,
                    successful_deals INTEGER DEFAULT 0,
                    reliability_score REAL DEFAULT 0.5,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS offers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id INTEGER REFERENCES search_requests(id),
                    supplier_id INTEGER REFERENCES suppliers(id),
                    source_id INTEGER REFERENCES sources(id),
                    raw_price_text TEXT,
                    price_usd_per_ton REAL,
                    price_original REAL,
                    price_currency TEXT DEFAULT 'CNY',
                    price_type TEXT DEFAULT 'indicative',
                    incoterms TEXT,
                    port TEXT,
                    min_order_tons REAL,
                    lead_time_days INTEGER,
                    packaging TEXT,
                    has_coa BOOLEAN DEFAULT 0,
                    has_msds BOOLEAN DEFAULT 0,
                    coa_url TEXT,
                    msds_url TEXT,
                    relevance_score REAL,
                    confidence_score REAL,
                    reviewer_verdict TEXT,
                    reviewer_notes TEXT,
                    source_url TEXT,
                    quote_date DATE,
                    raw_data TEXT,
                    found_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS market_benchmarks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id INTEGER REFERENCES search_requests(id),
                    cas_number TEXT,
                    source_name TEXT,
                    price_cny_per_ton REAL,
                    price_usd_per_ton REAL,
                    trend_30d TEXT,
                    trend_percent REAL,
                    market_notes TEXT,
                    data_date DATE,
                    found_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id INTEGER REFERENCES search_requests(id),
                    offer_id INTEGER REFERENCES offers(id),
                    product_accuracy INTEGER CHECK(product_accuracy BETWEEN 1 AND 5),
                    price_accuracy INTEGER CHECK(price_accuracy BETWEEN 1 AND 5),
                    supplier_quality INTEGER CHECK(supplier_quality BETWEEN 1 AND 5),
                    document_quality INTEGER CHECK(document_quality BETWEEN 1 AND 5),
                    commercial_usefulness INTEGER CHECK(commercial_usefulness BETWEEN 1 AND 5),
                    overall_score INTEGER CHECK(overall_score BETWEEN 1 AND 5),
                    actual_price_usd REAL,
                    deal_completed BOOLEAN DEFAULT 0,
                    comment TEXT,
                    rated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS agent_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id INTEGER REFERENCES search_requests(id),
                    agent_name TEXT NOT NULL,
                    status TEXT,
                    confidence REAL,
                    output_data TEXT,
                    errors TEXT,
                    duration_seconds REAL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS prompt_versions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_name TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    prompt_text TEXT NOT NULL,
                    change_summary TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_offers_request ON offers(request_id);
                CREATE INDEX IF NOT EXISTS idx_offers_supplier ON offers(supplier_id);
                CREATE INDEX IF NOT EXISTS idx_suppliers_type ON suppliers(supplier_type);
                CREATE INDEX IF NOT EXISTS idx_feedback_request ON feedback(request_id);
                CREATE INDEX IF NOT EXISTS idx_products_cas ON products(cas_number);
                CREATE INDEX IF NOT EXISTS idx_benchmarks_cas ON market_benchmarks(cas_number);
            """)

    def _serialize_json_fields(self, kwargs: dict) -> dict:
        result = {}
        json_fields = {
            "common_grades", "synonyms_en", "synonyms_cn", "platform_urls",
            "contacts", "certifications", "evidence", "normalized_profile",
            "config", "output_data", "errors", "raw_data",
        }
        for k, v in kwargs.items():
            if k in json_fields and v is not None and not isinstance(v, str):
                result[k] = json.dumps(v, ensure_ascii=False)
            else:
                result[k] = v
        return result

    def _insert(self, table: str, **kwargs) -> int:
        kwargs = self._serialize_json_fields(kwargs)
        cols = ", ".join(kwargs.keys())
        placeholders = ", ".join(["?"] * len(kwargs))
        with self.transaction() as conn:
            cur = conn.execute(
                f"INSERT INTO {table} ({cols}) VALUES ({placeholders})",
                list(kwargs.values()),
            )
            return cur.lastrowid

    def _get_one(self, table: str, where: str, params: tuple) -> dict | None:
        row = self.conn.execute(f"SELECT * FROM {table} WHERE {where}", params).fetchone()
        return dict(row) if row else None

    def _get_many(self, table: str, where: str, params: tuple) -> list[dict]:
        rows = self.conn.execute(f"SELECT * FROM {table} WHERE {where}", params).fetchall()
        return [dict(r) for r in rows]

    # --- Products ---
    def add_product(self, **kwargs) -> int:
        return self._insert("products", **kwargs)

    def get_product_by_cas(self, cas: str) -> dict | None:
        return self._get_one("products", "cas_number = ?", (cas,))

    def get_product_by_name(self, name: str) -> dict | None:
        return self._get_one("products", "canonical_name = ? COLLATE NOCASE", (name,))

    # --- Search Requests ---
    def create_search_request(self, **kwargs) -> int:
        return self._insert("search_requests", **kwargs)

    def update_search_request_status(self, request_id: int, status: str):
        with self.transaction() as conn:
            conn.execute(
                "UPDATE search_requests SET status = ? WHERE id = ?",
                (status, request_id),
            )

    # --- Suppliers ---
    def add_supplier(self, **kwargs) -> int:
        return self._insert("suppliers", **kwargs)

    def get_supplier_by_name(self, name_en: str) -> dict | None:
        return self._get_one("suppliers", "name_en = ? COLLATE NOCASE", (name_en,))

    # --- Offers ---
    def add_offer(self, **kwargs) -> int:
        return self._insert("offers", **kwargs)

    def get_offers_by_request(self, request_id: int) -> list[dict]:
        return self._get_many("offers", "request_id = ?", (request_id,))

    # --- Benchmarks ---
    def add_benchmark(self, **kwargs) -> int:
        return self._insert("market_benchmarks", **kwargs)

    # --- Feedback ---
    def add_feedback(self, **kwargs) -> int:
        return self._insert("feedback", **kwargs)

    # --- Agent Runs ---
    def add_agent_run(self, **kwargs) -> int:
        return self._insert("agent_runs", **kwargs)

    # --- Sources ---
    def get_source_by_domain(self, domain: str) -> dict | None:
        return self._get_one("sources", "domain = ?", (domain,))

    def add_source(self, **kwargs) -> int:
        return self._insert("sources", **kwargs)

    def seed_sources(self):
        sources = [
            ("alibaba.com", "marketplace"),
            ("1688.com", "marketplace"),
            ("made-in-china.com", "marketplace"),
            ("chemnet.com", "chemical_portal"),
            ("lookchem.com", "chemical_portal"),
            ("guidechem.com", "chemical_portal"),
            ("molbase.com", "chemical_portal"),
            ("sunsirs.com", "price_index"),
            ("100ppi.com", "price_index"),
        ]
        for domain, stype in sources:
            if not self.get_source_by_domain(domain):
                self.add_source(domain=domain, source_type=stype)

    def close(self):
        self.conn.close()
