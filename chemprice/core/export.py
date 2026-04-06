"""Экспорт результатов в CSV/JSON."""
import csv
import json
import os
import logging
from datetime import datetime
from chemprice.core.db import Database

logger = logging.getLogger(__name__)

OUTPUT_DIR = "output"

class Exporter:
    def __init__(self, db: Database):
        self.db = db
        os.makedirs(OUTPUT_DIR, exist_ok=True)

    def export_offers_csv(self, request_id: int = None, filepath: str = None) -> str:
        """Экспорт офферов в CSV."""
        if request_id:
            offers = self.db.get_offers_by_request(request_id)
        else:
            offers = self.db.get_recent_offers(days=30)

        if not filepath:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(OUTPUT_DIR, f"offers_{ts}.csv")

        if not offers:
            logger.warning("No offers to export")
            return filepath

        fields = ["id", "supplier_name", "price_usd_per_ton", "price_currency", "incoterms",
                  "port", "min_order_tons", "packaging", "has_coa", "has_msds",
                  "source_url", "quote_date", "found_at"]

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for offer in offers:
                writer.writerow(offer)

        logger.info(f"Exported {len(offers)} offers to {filepath}")
        return filepath

    def export_suppliers_csv(self, filepath: str = None) -> str:
        """Экспорт поставщиков в CSV."""
        suppliers = self.db.get_top_suppliers(limit=100)
        if not filepath:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(OUTPUT_DIR, f"suppliers_{ts}.csv")

        fields = ["id", "name_en", "name_cn", "supplier_type", "trust_score",
                  "province", "website", "total_offers", "successful_deals"]

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            for s in suppliers:
                writer.writerow(s)

        logger.info(f"Exported {len(suppliers)} suppliers to {filepath}")
        return filepath

    def export_request_json(self, request_id: int, filepath: str = None) -> str:
        """Экспорт полного результата запроса в JSON."""
        request = self.db.get_search_request(request_id)
        if not request:
            raise ValueError(f"Request #{request_id} not found")

        offers = self.db.get_offers_by_request(request_id)
        agent_runs = self.db.get_agent_runs_by_request(request_id)

        result = {
            "request": request,
            "offers": offers,
            "agent_runs": agent_runs,
            "exported_at": datetime.utcnow().isoformat(),
        }

        if not filepath:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(OUTPUT_DIR, f"request_{request_id}_{ts}.json")

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2, default=str)

        logger.info(f"Exported request #{request_id} to {filepath}")
        return filepath
