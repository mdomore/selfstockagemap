import re

from ._parsers import parse_json_ld_geo, parse_lat_lon_pair
from ._sitemap import load_sitemap_urls
from .http import fetch
from .models import Centre

SITEMAP_URL = "https://selfstock.com/sitemaps/centers/sitemap.xml"
BRAND = "Selfstock"


def _centre_urls() -> list[str]:
    return sorted(
        loc
        for loc in load_sitemap_urls(SITEMAP_URL)
        if "/centres-de-selfstockage/france/" in loc
    )


def _parse_page(url: str, html: str) -> Centre | None:
    parsed = parse_json_ld_geo(html)
    if parsed:
        name, street, city, postal_code, lat, lon = parsed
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
    coords = parse_lat_lon_pair(html)
    if not coords:
        return None
    lat, lon = coords
    slug = url.rsplit("/", 1)[-1]
    return Centre(
        brand=BRAND,
        name=f"Selfstock {slug}",
        address="",
        city=slug,
        postal_code=re.search(r"\b(\d{2})-", slug).group(1) + "000"
        if re.search(r"\b(\d{2})-", slug)
        else "",
        lat=lat,
        lon=lon,
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Selfstock: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url, delay=0.12)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
        if index % 30 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Selfstock: {len(centres)} centres collectés", flush=True)
    return centres
