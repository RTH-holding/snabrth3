"""ChemPrice AI — CLI entry point."""
import argparse
import json
import logging
import sys

from chemprice.core.db import Database
from chemprice.core.config import Config
from chemprice.core.seed_data import seed
from chemprice.core.export import Exporter
from chemprice.core.feedback import FeedbackProcessor
from chemprice.orchestrator.pipeline import Pipeline
from chemprice.orchestrator.batch import BatchProcessor
from chemprice.orchestrator.strategy import StrategySelector
from chemprice.learning.recalculate import LearningEngine
from chemprice.bot.formatters import format_telegram_report


def main():
    parser = argparse.ArgumentParser(description="ChemPrice AI — Chemical Price Intelligence")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # price
    price_parser = subparsers.add_parser("price", help="Search price for a chemical product")
    price_parser.add_argument("query", nargs="+", help="Product name/description")
    price_parser.add_argument("--skip-verifier", action="store_true", help="Skip verification step")
    price_parser.add_argument("--no-cache", action="store_true", help="Skip cache, force fresh search")

    # batch
    batch_parser = subparsers.add_parser("batch", help="Batch search from file")
    batch_parser.add_argument("file", help="File with product list (one per line)")
    batch_parser.add_argument("--skip-verifier", action="store_true")

    # init
    subparsers.add_parser("init", help="Initialize database and seed data")

    # stats
    subparsers.add_parser("stats", help="Show statistics")

    # export
    export_parser = subparsers.add_parser("export", help="Export data")
    export_parser.add_argument("type", choices=["offers", "suppliers", "request"], help="What to export")
    export_parser.add_argument("--request-id", type=int, help="Request ID (for offers/request export)")
    export_parser.add_argument("--format", choices=["csv", "json"], default="csv")

    # feedback
    fb_parser = subparsers.add_parser("feedback", help="Submit feedback")
    fb_parser.add_argument("request_id", type=int)
    fb_parser.add_argument("--overall", type=int, required=True, choices=[1, 2, 3, 4, 5])
    fb_parser.add_argument("--product", type=int, default=3, choices=[1, 2, 3, 4, 5])
    fb_parser.add_argument("--price", type=int, default=3, choices=[1, 2, 3, 4, 5])
    fb_parser.add_argument("--supplier", type=int, default=3, choices=[1, 2, 3, 4, 5])
    fb_parser.add_argument("--document", type=int, default=3, choices=[1, 2, 3, 4, 5])
    fb_parser.add_argument("--usefulness", type=int, default=3, choices=[1, 2, 3, 4, 5])
    fb_parser.add_argument("--actual-price", type=float)
    fb_parser.add_argument("--comment", type=str)

    # learn
    subparsers.add_parser("learn", help="Run learning recalculation")

    # products
    products_parser = subparsers.add_parser("products", help="List or search products")
    products_parser.add_argument("--search", type=str, help="Search keyword")

    # suppliers
    suppliers_parser = subparsers.add_parser("suppliers", help="List top suppliers")
    suppliers_parser.add_argument("--category", type=str)
    suppliers_parser.add_argument("--limit", type=int, default=20)

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    config = Config()
    db = Database(config.DB_PATH)
    db.init_db()

    if args.command == "init":
        seed(db)
        StrategySelector(db).seed_default_strategies()
        print("Database initialized and seeded.")

    elif args.command == "price":
        query = " ".join(args.query)
        from chemprice.core.cache import ResultCache
        if not args.no_cache:
            cache = ResultCache(db)
            cached = cache.get_cached_result(query)
            if cached:
                print(f"[CACHED from {cached.get('cached_from', '?')}]")
                report = cached.get("report", "")
                if report:
                    print(report)
                else:
                    print(json.dumps(cached.get("analyst_output", {}), indent=2, ensure_ascii=False))
                return

        pipeline = Pipeline(db=db, config=config)
        result = pipeline.run(query, skip_verifier=args.skip_verifier)

        if result.get("report"):
            print(result["report"])
        else:
            if result.get("analyst_output"):
                report = format_telegram_report(
                    result["analyst_output"],
                    request_id=result["request_id"],
                    duration_minutes=result["duration_seconds"] / 60,
                )
                print(report)
            else:
                print(json.dumps(result, indent=2, ensure_ascii=False))

        print(f"\n[Request #{result['request_id']} | {result['status']} | {result['agents_called']} agents | {result['duration_seconds']}s]")

    elif args.command == "batch":
        bp = BatchProcessor(db=db)
        result = bp.process_batch_from_file(args.file, skip_verifier=args.skip_verifier)
        print(f"Batch: {result['completed']} completed, {result['cached']} cached, {result['failed']} failed")
        print(f"Duration: {result['duration_seconds']}s")

    elif args.command == "stats":
        stats = db.get_stats()
        print("ChemPrice AI Statistics:")
        for k, v in stats.items():
            print(f"  {k}: {v}")

    elif args.command == "export":
        exporter = Exporter(db)
        if args.type == "offers":
            path = exporter.export_offers_csv(request_id=args.request_id)
        elif args.type == "suppliers":
            path = exporter.export_suppliers_csv()
        elif args.type == "request":
            if not args.request_id:
                print("Error: --request-id required for request export")
                sys.exit(1)
            path = exporter.export_request_json(args.request_id)
        print(f"Exported to: {path}")

    elif args.command == "feedback":
        fp = FeedbackProcessor(db)
        fid = fp.submit_feedback(
            request_id=args.request_id,
            product_accuracy=args.product,
            price_accuracy=args.price,
            supplier_quality=args.supplier,
            document_quality=args.document,
            commercial_usefulness=args.usefulness,
            overall_score=args.overall,
            actual_price_usd=args.actual_price,
            comment=args.comment,
        )
        print(f"Feedback #{fid} saved.")

    elif args.command == "learn":
        engine = LearningEngine(db)
        result = engine.run_all()
        print(json.dumps(result, indent=2))

    elif args.command == "products":
        if args.search:
            products = db.search_products(args.search)
        else:
            products = db.get_all_products()
        for p in products:
            cas = p.get("cas_number", "—")
            cat = p.get("category", "—")
            print(f"  {p['canonical_name']} | CAS: {cas} | {cat}")
        print(f"\nTotal: {len(products)}")

    elif args.command == "suppliers":
        if args.category:
            suppliers = db.get_suppliers_by_category(args.category)
        else:
            suppliers = db.get_top_suppliers(args.limit)
        for s in suppliers:
            stype = s.get("supplier_type", "?")
            trust = s.get("trust_score", 0)
            print(f"  {s['name_en']} | {stype} | trust: {trust:.2f}")
        print(f"\nTotal: {len(suppliers)}")

    else:
        parser.print_help()

    db.close()


if __name__ == "__main__":
    main()
