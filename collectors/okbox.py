import re

from .http import fetch
from .models import Centre

LISTING_URL = "https://okbox.fr/nos-centres/"
BRAND = "Okbox"


def _centre_urls() -> list[str]:
    html = fetch(LISTING_URL, delay=0)
    if not html:
        return []
    return sorted(
        set(re.findall(r'href="(https://okbox\.fr/nos-centres/[^"]+)"', html))
    )


def _field(block: str, key: str) -> str:
    match = re.search(rf'"{key}":"([^"]+)"', block)
    return match.group(1) if match else ""


def _parse_page(url: str, html: str) -> Centre | None:
    start = html.find("SelfStorage")
    if start < 0:
        return None
    block = html[start : start + 3000]
    lat = _field(block, "latitude")
    lon = _field(block, "longitude")
    if not lat or not lon:
        return None
    return Centre(
        brand=BRAND,
        name=_field(block, "name"),
        address=_field(block, "streetAddress"),
        city=_field(block, "addressLocality"),
        postal_code=_field(block, "postalCode"),
        lat=float(lat),
        lon=float(lon),
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Okbox: {len(urls)} pages à parcourir", flush=True)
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
    print(f"Okbox: {len(centres)} centres collectés", flush=True)
    return centres
