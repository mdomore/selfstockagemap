import json
import math
from typing import Any

from collectors.http import fetch
from collectors.models import Centre

OVERSEAS_DEPARTMENTS = {
    "971", "972", "973", "974", "975", "976", "977", "978",
    "984", "986", "987", "988", "989",
}

COMMUNES_URL = (
    "https://geo.api.gouv.fr/communes"
    "?fields=nom,code,departement,population,centre"
    "&format=json&geometry=centre"
)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * radius * math.asin(math.sqrt(a))


def _coords(centre: Centre | dict) -> tuple[float, float]:
    if isinstance(centre, dict):
        return float(centre["lat"]), float(centre["lon"])
    return centre.lat, centre.lon


def _label(centre: Centre | dict, key: str) -> str:
    return centre[key] if isinstance(centre, dict) else getattr(centre, key)


def nearest_centre(
    lat: float, lon: float, centres: list[Centre | dict]
) -> tuple[float, Centre | dict | None]:
    if not centres:
        return float("inf"), None
    best_dist = float("inf")
    best_centre = None
    for centre in centres:
        clat, clon = _coords(centre)
        dist = haversine_km(lat, lon, clat, clon)
        if dist < best_dist:
            best_dist = dist
            best_centre = centre
    return best_dist, best_centre


def load_communes(min_population: int = 20_000) -> list[dict[str, Any]]:
    raw = fetch(COMMUNES_URL, delay=0, timeout=90)
    if not raw:
        raise RuntimeError("Impossible de charger les communes depuis geo.api.gouv.fr")
    communes = []
    for commune in json.loads(raw):
        population = commune.get("population") or 0
        centre = commune.get("centre")
        if population < min_population or not centre:
            continue
        lon, lat = centre["coordinates"]
        communes.append(
            {
                "nom": commune["nom"],
                "code": commune["code"],
                "departement": commune["departement"]["code"],
                "population": population,
                "lat": lat,
                "lon": lon,
            }
        )
    return communes


def analyze_gaps(
    centres: list[Centre],
    min_population: int = 20_000,
    distance_threshold_km: float = 30.0,
) -> dict[str, Any]:
    communes = load_communes(min_population=min_population)
    underserved: list[dict[str, Any]] = []

    for commune in communes:
        distance, nearest = nearest_centre(commune["lat"], commune["lon"], centres)
        if commune["departement"] in OVERSEAS_DEPARTMENTS:
            continue
        if distance > distance_threshold_km:
            underserved.append(
                {
                    **commune,
                    "distance_km": round(distance, 1),
                    "nearest_brand": _label(nearest, "brand") if nearest else None,
                    "nearest_name": _label(nearest, "name") if nearest else None,
                }
            )

    underserved.sort(key=lambda row: (-row["population"], -row["distance_km"]))

    dept_stats: dict[str, dict[str, Any]] = {}
    for centre in centres:
        postal_code = _label(centre, "postal_code")
        dept = postal_code[:2] if postal_code else "??"
        if dept == "20":
            dept = "2A" if postal_code.startswith("200") else "2B"
        stats = dept_stats.setdefault(
            dept, {"departement": dept, "centres": 0, "brands": set()}
        )
        stats["centres"] += 1
        stats["brands"].add(_label(centre, "brand"))

    for commune in communes:
        dept = commune["departement"]
        stats = dept_stats.setdefault(
            dept, {"departement": dept, "centres": 0, "brands": set()}
        )
        stats["population"] = stats.get("population", 0) + commune["population"]

    dept_rows = []
    for dept, stats in sorted(dept_stats.items()):
        population = stats.get("population", 0)
        dept_rows.append(
            {
                "departement": dept,
                "centres": stats["centres"],
                "brands": sorted(stats["brands"]),
                "population": population,
                "centres_per_100k": round(
                    stats["centres"] / population * 100_000, 2
                )
                if population
                else None,
            }
        )

    zero_coverage = [row for row in dept_rows if row["centres"] == 0 and row["population"]]
    zero_coverage.sort(key=lambda row: -row["population"])

    return {
        "threshold_km": distance_threshold_km,
        "min_population": min_population,
        "communes_analyzed": len(communes),
        "underserved_cities": underserved,
        "departments": dept_rows,
        "departments_without_coverage": zero_coverage,
    }
