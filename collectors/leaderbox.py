import re

from ._parsers import parse_json_ld_geo
from .http import fetch
from .models import Centre

LISTING_URL = "https://www.leaderbox.fr/nos-centres/"
BRAND = "Leaderbox"


def _centre_urls() -> list[str]:
    html = fetch(LISTING_URL, delay=0)
    if not html:
        return []
    return sorted(
        set(
            re.findall(
                r'href="(https://www\.leaderbox\.fr/nos-centres/[^"]+)"', html
            )
        )
    )


def _parse_page(url: str, html: str) -> Centre | None:
    parsed = parse_json_ld_geo(html)
    if not parsed:
        return None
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


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Leaderbox: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for url in urls:
        html = fetch(url)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
    print(f"Leaderbox: {len(centres)} centres collectés", flush=True)
    return centres
