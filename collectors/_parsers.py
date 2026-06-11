import html as html_lib
import json
import re
from typing import Optional

from .models import Centre


def parse_json_ld_geo(html: str) -> Optional[tuple[str, str, str, str, float, float]]:
    for match in re.finditer(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    ):
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        if data.get("@type") not in ("SelfStorage", "LocalBusiness", "Store"):
            continue

        name = data.get("name", "")
        address = data.get("address", {})
        street = ""
        city = ""
        postal_code = ""
        if isinstance(address, dict):
            street = address.get("streetAddress", "")
            city = address.get("addressLocality", "")
            postal_code = address.get("postalCode", "")
        elif isinstance(address, str):
            street = address

        geo = data.get("geo", {})
        lat = data.get("latitude", geo.get("latitude") if isinstance(geo, dict) else None)
        lon = data.get("longitude", geo.get("longitude") if isinstance(geo, dict) else None)
        if lat is None or lon is None:
            continue
        return name, street, city, postal_code, float(lat), float(lon)
    return None


def parse_meta_geo(html: str) -> Optional[tuple[float, float]]:
    lat = re.search(r'itemprop="latitude" content="([^"]+)"', html)
    lon = re.search(r'itemprop="longitude" content="([^"]+)"', html)
    if lat and lon:
        return float(lat.group(1)), float(lon.group(1))
    return None


def parse_lat_lon_pair(html: str) -> Optional[tuple[float, float]]:
    match = re.search(
        r'"latitude"\s*:\s*"?([0-9.]+)"?\s*,\s*"longitude"\s*:\s*"?([0-9.]+)"?',
        html,
        re.S,
    )
    if match:
        return float(match.group(1)), float(match.group(2))
    return None


def parse_map_coords(html: str) -> Optional[tuple[float, float]]:
    match = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", html)
    if match:
        return float(match.group(1)), float(match.group(2))
    return None


def parse_shurgard_page(url: str, html: str, brand: str) -> Optional[Centre]:
    coords = parse_meta_geo(html)
    if not coords:
        return None
    lat, lon = coords
    name = re.search(r'itemprop="name" content="([^"]+)"', html)
    street = re.search(r'itemprop="streetAddress" content="([^"]+)"', html)
    city = re.search(r'itemprop="addressLocality" content="([^"]+)"', html)
    postal = re.search(r'itemprop="postalCode" content="([^"]+)"', html)
    return Centre(
        brand=brand,
        name=name.group(1) if name else url.rsplit("/", 1)[-1],
        address=street.group(1) if street else "",
        city=city.group(1) if city else "",
        postal_code=postal.group(1) if postal else "",
        lat=lat,
        lon=lon,
        url=url,
    )


def parse_js_centre_vars(url: str, html: str, brand: str) -> Optional[Centre]:
    lat = re.search(r'centre_lat\s*=\s*"?([0-9.]+)"?', html)
    lon = re.search(r'centre_lon\s*=\s*"?([0-9.]+)"?', html)
    addr = re.search(r'adresse\s*=\s*"([^"]+)"', html)
    if not lat or not lon:
        return None
    address = html_lib.unescape(addr.group(1)) if addr else ""
    postal_match = re.search(r"\b(\d{5})\b", address)
    city = address.split(postal_match.group(1))[-1].strip() if postal_match else ""
    title = re.search(r"<h1[^>]*>([^<]+)</h1>", html)
    return Centre(
        brand=brand,
        name=title.group(1).strip() if title else address,
        address=address,
        city=city,
        postal_code=postal_match.group(1) if postal_match else "",
        lat=float(lat.group(1)),
        lon=float(lon.group(1)),
        url=url,
    )


def parse_default_lat_lng(url: str, html: str, brand: str) -> Optional[Centre]:
    lat = re.search(r'"default_lat":"([0-9.]+)"', html)
    lon = re.search(r'"default_lng":"([0-9.]+)"', html)
    if not lat or not lon:
        return None
    title = re.search(r"<title>([^<]+)</title>", html)
    name = title.group(1).split("|")[0].strip() if title else url.rsplit("/", 2)[-2]
    return Centre(
        brand=brand,
        name=name,
        address="",
        city=url.rsplit("/", 2)[-2].replace("-", " ").title(),
        postal_code="",
        lat=float(lat.group(1)),
        lon=float(lon.group(1)),
        url=url,
    )
