import json
import subprocess

from .models import Centre

BRAND = "Autre (OSM)"
OVERPASS_URL = "https://overpass.kumi.systems/api/interpreter"

# Requêtes par zone pour éviter les timeouts
ZONES = [
    ("IDF", 'area["ISO3166-2"="FR-IDF"][admin_level=4]->.a;'),
    ("Nord", 'area["ISO3166-2"="FR-HDF"][admin_level=4]->.a;'),
    ("Est", 'area["ISO3166-2"="FR-GES"][admin_level=4]->.a;'),
    ("Bretagne", 'area["ISO3166-2"="FR-BRE"][admin_level=4]->.a;'),
    ("Normandie", 'area["ISO3166-2"="FR-NOR"][admin_level=4]->.a;'),
    ("Centre", 'area["ISO3166-2"="FR-CVL"][admin_level=4]->.a;'),
    ("AURA", 'area["ISO3166-2"="FR-ARA"][admin_level=4]->.a;'),
    ("PACA", 'area["ISO3166-2"="FR-PAC"][admin_level=4]->.a;'),
    ("Occitanie", 'area["ISO3166-2"="FR-OCC"][admin_level=4]->.a;'),
    ("NA", 'area["ISO3166-2"="FR-NAQ"][admin_level=4]->.a;'),
    ("PDL", 'area["ISO3166-2"="FR-PDL"][admin_level=4]->.a;'),
    ("BFC", 'area["ISO3166-2"="FR-BFC"][admin_level=4]->.a;'),
]


def _query_zone(zone_def: str) -> list[dict]:
    query = f"""
[out:json][timeout:60];
{zone_def}
(
  node["shop"="storage_rental"](area.a);
  node["amenity"="storage"](area.a);
);
out body;
"""
    try:
        result = subprocess.run(
            [
                "curl",
                "-sL",
                "-X",
                "POST",
                OVERPASS_URL,
                "--data-urlencode",
                f"data={query}",
            ],
            capture_output=True,
            text=True,
            check=True,
            timeout=90,
        )
    except subprocess.TimeoutExpired as exc:
        raise OSError("timeout") from exc
    if not result.stdout.strip():
        raise json.JSONDecodeError("empty response", "", 0)
    return json.loads(result.stdout).get("elements", [])


def _brand_from_tags(tags: dict) -> str:
    for key in ("brand", "operator", "name"):
        value = tags.get(key)
        if value:
            return value
    return BRAND


def collect() -> list[Centre]:
    print("OSM: requêtes Overpass par région…", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()

    for label, zone_def in ZONES:
        try:
            elements = _query_zone(zone_def)
        except (
            subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
            json.JSONDecodeError,
            OSError,
        ) as exc:
            print(f"  ! OSM {label}: {exc}", flush=True)
            continue

        added = 0
        for element in elements:
            if element.get("type") != "node":
                continue
            lat = element.get("lat")
            lon = element.get("lon")
            if lat is None or lon is None:
                continue
            tags = element.get("tags", {})
            name = tags.get("name", "Box stockage")
            street_parts = [tags.get("addr:housenumber", ""), tags.get("addr:street", "")]
            address = " ".join(part for part in street_parts if part).strip()
            brand = _brand_from_tags(tags)
            centre = Centre(
                brand=brand if brand != BRAND else BRAND,
                name=name,
                address=address,
                city=tags.get("addr:city", ""),
                postal_code=tags.get("addr:postcode", ""),
                lat=float(lat),
                lon=float(lon),
                url=tags.get("website", ""),
            )
            if centre.key not in seen:
                seen.add(centre.key)
                centres.append(centre)
                added += 1
        print(f"  OSM {label}: +{added}", flush=True)

    print(f"OSM: {len(centres)} centres collectés", flush=True)
    return centres
