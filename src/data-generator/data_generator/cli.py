"""Unified CLI entrypoint for AVIS seed data generation.

Usage:
    avis-seed                           # Seed all containers
    avis-seed --dry-run                 # Print without writing
    avis-seed --container farmer-profiles  # Seed one container
    avis-seed --clear                   # Wipe existing data first
    avis-seed --verbose                 # Detailed logging
    avis-seed --export                  # Export seed data as JSON to data/seed/
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

from data_generator.generators import (
    farmer_profiles,
    buyer_profiles,
    weather_observations,
    market_prices,
    agent_registry,
    conversations,
    matching_records,
    alert_records,
)

logger = logging.getLogger("avis-data-generator")

# Registry: container_name → (generator_module, partition_key_property)
GENERATORS: list[tuple[str, object, str]] = [
    ("farmer-profiles", farmer_profiles, "farmerId"),
    ("buyer-profiles", buyer_profiles, "buyerId"),
    ("weather-observations", weather_observations, "regionId"),
    ("market-prices", market_prices, "regionId"),
    ("agent-registry", agent_registry, "agentId"),
    ("conversations", conversations, "farmerId"),
    ("matching-records", matching_records, "matchId"),
    ("alert-records", alert_records, "regionId"),
]


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="avis-seed",
        description="AVIS unified seed data generator for Cosmos DB",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print generated data without writing to Cosmos DB",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Delete existing data before seeding",
    )
    parser.add_argument(
        "--container",
        type=str,
        default=None,
        help="Only seed a specific container (e.g. farmer-profiles)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="Export seed data as JSON files to data/seed/",
    )
    return parser.parse_args(argv)


def _export_json(container_name: str, items: list[dict]) -> None:
    """Write seed data to data/seed/<container>.json for version control."""
    repo_root = Path(__file__).resolve().parents[2]  # src/data-generator/data_generator → repo root
    # Adjust: data_generator is 3 levels deep from repo root
    # __file__ = src/data-generator/data_generator/cli.py
    # parents: [0]=data_generator, [1]=data-generator, [2]=src, [3]=repo root
    seed_dir = Path(__file__).resolve().parents[3] / "data" / "seed"
    seed_dir.mkdir(parents=True, exist_ok=True)
    path = seed_dir / f"{container_name}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2, default=str)
    logger.info("Exported %d items to %s", len(items), path)


def main(argv: list[str] | None = None) -> None:
    args = _parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )

    container_filter = args.container
    valid_names = {name for name, _, _ in GENERATORS}
    if container_filter and container_filter not in valid_names:
        logger.error("Unknown container: %s. Valid: %s", container_filter, ", ".join(sorted(valid_names)))
        sys.exit(1)

    total_items = 0

    for container_name, generator_mod, pk_property in GENERATORS:
        if container_filter and container_name != container_filter:
            continue

        logger.info("── %s ──", container_name)

        # Generate data
        items = generator_mod.generate()
        logger.info("  Generated %d items", len(items))

        # Export to JSON if requested
        if args.export:
            _export_json(container_name, items)

        # Clear existing data if requested
        if args.clear and not args.dry_run:
            from data_generator.cosmos_client import clear_container
            deleted = clear_container(container_name, pk_property)
            logger.info("  Cleared %d existing items", deleted)

        # Upsert to Cosmos DB
        if args.dry_run:
            for item in items:
                logger.info("  [DRY-RUN] %s", item.get("id"))
            total_items += len(items)
        else:
            from data_generator.cosmos_client import upsert_items
            count = upsert_items(container_name, items, dry_run=False, verbose=args.verbose)
            total_items += count
            logger.info("  Upserted %d items", count)

    action = "generated" if args.dry_run else "seeded"
    logger.info("Done. %s %d total items across %s.",
                action.capitalize(), total_items,
                container_filter or "all containers")


if __name__ == "__main__":
    main()
