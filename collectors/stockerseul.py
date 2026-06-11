import re

from ._parsers import parse_default_lat_lng
from .http import fetch
from .models import Centre

LISTING_URL = "https://www.stockerseul.com/tous-les-centres-de-stockage/"
BRAND = "Stockerseul"


def _centre_urls() -> list[str]:
    html = fetch(LISTING_URL, delay=0)
    if not html:
        return []
    return sorted(
        set(
            re.findall(
                r'href="(https://www\.stockerseul\.com/centre-de-stockage/[^"]+)"',
                html,
            )
        )
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Stockerseul: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url, delay=0.15)
        if not html:
            continue
        centre = parse_default_lat_lng(url, html, BRAND)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
        if index % 15 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Stockerseul: {len(centres)} centres collectés", flush=True)
    return centres
