import re

from ._parsers import parse_js_centre_vars
from .http import fetch
from .models import Centre

LISTING_URL = "https://achacunsonbox.com/nos-agences"
BRAND = "À Chacun son Box"


def _centre_urls() -> list[str]:
    html = fetch(LISTING_URL, delay=0)
    if not html:
        return []
    return sorted(
        set(
            re.findall(
                r'href="(https://achacunsonbox\.com/centre-self-stockage/[^"]+)"',
                html,
            )
        )
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"À Chacun son Box: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url, delay=0.2)
        if not html:
            continue
        centre = parse_js_centre_vars(url, html, BRAND)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
        if index % 15 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"À Chacun son Box: {len(centres)} centres collectés", flush=True)
    return centres
