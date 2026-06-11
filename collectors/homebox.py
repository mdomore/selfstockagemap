import json
import re

from ._sitemap import load_sitemap_urls
from .http import fetch
from .models import Centre

SITEMAP_URL = "https://www.homebox.fr/sitemap.xml"
BRAND = "Homebox"


def _sitemap_urls() -> list[str]:
    return sorted(
        loc
        for loc in load_sitemap_urls(SITEMAP_URL)
        if "/liste-des-gardes-meubles/garde-meuble-" in loc and loc.endswith(".html")
    )


def _street_from_ld_address(address: str) -> str:
    return address.split(",")[0].strip().lower()


def _parse_page(url: str, html: str) -> Centre | None:
    name = ""
    for match in re.finditer(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    ):
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if data.get("@type") == "SelfStorage":
            name = data.get("name", "")
            ld_address = data.get("address", "")
            break
    else:
        return None

    street = _street_from_ld_address(ld_address)
    if not street:
        return None

    pattern = re.compile(
        rf'\\"address\\":\\"([^\\"]*{re.escape(street[:20])}[^\\"]*)\\"'
        rf'.{{0,120}}?\\"latitude\\":([0-9.-]+).{{0,60}}?\\"longitude\\":([0-9.-]+)',
        re.I | re.S,
    )
    match = pattern.search(html)
    if not match:
        return None

    raw_address, lat, lon = match.group(1), float(match.group(2)), float(match.group(3))
    full_address = ld_address or raw_address
    postal_match = re.search(r"\b(\d{5})\b", full_address)
    city_match = re.search(r"\b\d{5}\s+([^,]+)", full_address)

    return Centre(
        brand=BRAND,
        name=name or raw_address,
        address=raw_address,
        city=city_match.group(1).strip() if city_match else "",
        postal_code=postal_match.group(1) if postal_match else "",
        lat=lat,
        lon=lon,
        url=url,
    )


def collect(limit: int | None = None) -> list[Centre]:
    urls = _sitemap_urls()
    if limit:
        urls = urls[:limit]
    print(f"Homebox: {len(urls)} pages à parcourir", flush=True)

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
        if index % 25 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Homebox: {len(centres)} centres collectés", flush=True)
    return centres
