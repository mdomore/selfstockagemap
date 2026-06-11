import re

from ._parsers import parse_map_coords
from .http import fetch
from .models import Centre

LISTING_URL = "https://www.locabox.fr/nos-agences"
BRAND = "Locabox"


def _centre_urls() -> list[str]:
    html = fetch(LISTING_URL, delay=0)
    if not html:
        return []
    links = re.findall(r'href="(/garde-meuble[^"]+)"', html)
    return sorted({f"https://www.locabox.fr{path}" for path in links})


def _parse_page(url: str, html: str) -> Centre | None:
    coords = parse_map_coords(html)
    if not coords:
        return None
    lat, lon = coords
    title = re.search(r"<title>([^<]+)</title>", html)
    name = title.group(1).split("|")[0].strip() if title else url.rsplit("/", 1)[-1]
    city_match = re.search(r"à\s+([^-|]+)", name)
    city = city_match.group(1).strip() if city_match else ""
    return Centre(
        brand=BRAND,
        name=name,
        address=city,
        city=city,
        postal_code="",
        lat=lat,
        lon=lon,
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Locabox: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
    print(f"Locabox: {len(centres)} centres collectés", flush=True)
    return centres
