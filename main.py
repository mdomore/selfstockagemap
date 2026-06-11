#!/usr/bin/env python3
import argparse
from pathlib import Path

from analyze.gaps import analyze_gaps, haversine_km
from build_map import build_map, save_json
from collectors.registry import COLLECTORS

OUTPUT_DIR = Path("output")


def parse_args() -> argparse.Namespace:
    brand_ids = sorted(COLLECTORS)
    parser = argparse.ArgumentParser(
        description="Cartographie des box en location en France"
    )
    parser.add_argument(
        "--brands",
        nargs="+",
        choices=[*brand_ids, "all"],
        default=["all"],
        help="Enseignes à collecter",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limite de pages Homebox (debug)",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=30.0,
        help="Distance (km) pour détecter une zone sous-dotée",
    )
    parser.add_argument(
        "--skip-collect",
        action="store_true",
        help="Utiliser output/centres.json existant",
    )
    return parser.parse_args()


def _dedupe_osm(centres: list[dict], min_km: float = 1.0) -> list[dict]:
    known = [c for c in centres if not c["brand"].endswith("(OSM)")]
    osm = [c for c in centres if c["brand"].endswith("(OSM)")]
    if not osm:
        return centres

    kept = []
    for centre in osm:
        too_close = any(
            haversine_km(centre["lat"], centre["lon"], other["lat"], other["lon"]) < min_km
            for other in known + kept
        )
        if not too_close:
            kept.append(centre)
    return known + kept


def collect_all(brands: list[str], limit: int | None) -> list[dict]:
    selected = set(brands)
    if "all" in selected:
        selected = set(COLLECTORS)

    centres: list[dict] = []
    seen: set[str] = set()
    for brand_id in sorted(selected):
        collector = COLLECTORS[brand_id]
        if brand_id == "homebox":
            batch = collector(limit=limit)
        else:
            batch = collector()
        for centre in batch:
            data = centre.to_dict()
            key = f"{data['brand']}|{data['lat']:.5f}|{data['lon']:.5f}"
            if key in seen:
                continue
            seen.add(key)
            centres.append(data)

    if "osm" in selected:
        centres = _dedupe_osm(centres)
    return centres


def main() -> None:
    args = parse_args()
    centres_path = OUTPUT_DIR / "centres.json"

    if args.skip_collect and centres_path.exists():
        import json

        centres = json.loads(centres_path.read_text(encoding="utf-8"))
        print(f"Chargé : {len(centres)} centres depuis {centres_path}")
    else:
        centres = collect_all(args.brands, args.limit)
        save_json(centres, centres_path)
        print(f"Sauvegardé : {centres_path}")

    print("Analyse des zones sous-dotées…")
    gaps = analyze_gaps(centres, distance_threshold_km=args.threshold)
    save_json(gaps, OUTPUT_DIR / "gaps.json")

    map_path = OUTPUT_DIR / "carte.html"
    build_map(centres, gaps, map_path)
    print(f"Carte : {map_path.resolve()}")

    from collections import Counter

    counts = Counter(c["brand"] for c in centres)
    print("\n--- Centres par enseigne ---")
    for brand, count in counts.most_common():
        print(f"  {brand}: {count}")

    print("\n--- Top 10 villes sans box proche ---")
    for city in gaps["underserved_cities"][:10]:
        print(
            f"  {city['nom']} ({city['departement']}) — "
            f"{city['population']:,} hab., {city['distance_km']} km"
        )

    print("\n--- Départements sans centre recensé ---")
    for dept in gaps["departments_without_coverage"][:10]:
        pop = dept.get("population") or 0
        print(f"  {dept['departement']} — {pop:,} hab. (villes >20k)")


if __name__ == "__main__":
    main()
