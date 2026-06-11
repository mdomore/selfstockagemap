import re

from ._parsers import parse_json_ld_geo, parse_lat_lon_pair
from ._sitemap import load_sitemap_urls
from .http import fetch
from .models import Centre

SITEMAP_URL = "https://www.mondialbox.com/sitemap.xml"
BRAND = "Mondialbox"


def _centre_urls() -> list[str]:
    urls = []
    for loc in load_sitemap_urls(SITEMAP_URL):
        if "/trouver-un-box/france/" not in loc:
            continue
        parts = loc.rstrip("/").split("/")
        if not parts[-1].startswith("centre-"):
            continue
        if len(parts) < 7:
            continue
        urls.append(loc)
    return sorted(set(urls))


def _parse_page(url: str, html: str) -> Centre | None:
    parsed = parse_json_ld_geo(html)
    if parsed:
        name, street, city, postal_code, lat, lon = parsed
    else:
        coords = parse_lat_lon_pair(html)
        if not coords:
            return None
        lat, lon = coords
        title = re.search(r"<h1[^>]*>([^<]+)</h1>", html)
        name = title.group(1).strip() if title else url.rsplit("/", 1)[-1]
        street, city, postal_code = "", "", ""

    title = re.search(r"<h1[^>]*>([^<]+)</h1>", html)
    if title:
        name = title.group(1).strip()

    return Centre(
        brand=BRAND,
        name=name,
        address=street,
        city=city,
        postal_code=postal_code,
        lat=lat,
        lon=lon,
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Mondialbox: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url, delay=0.15)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
        if index % 20 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Mondialbox: {len(centres)} centres collectés", flush=True)
    return centres
