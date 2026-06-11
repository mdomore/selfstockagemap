import html as html_lib
import re

from .http import fetch
from .models import Centre

ENTRY_URL = "https://www.unepieceenplus.com/garde-meuble/"
BRAND = "Une Pièce en Plus"

CENTRE_PATTERN = re.compile(
    r'"@type":\s*"SelfStorage"[\s\S]*?'
    r'"name":"([^"]+)"[\s\S]*?'
    r'"streetAddress":\s*"([^"]+)"[\s\S]*?'
    r'"addressLocality":\s*"([^"]+)"[\s\S]*?'
    r'"postalCode":\s*"([^"]+)"[\s\S]*?'
    r'"latitude":"([0-9.]+)"[\s\S]*?'
    r'"longitude":"([0-9.]+)"'
)


def _discover_centre_urls() -> list[str]:
    html = fetch(ENTRY_URL, delay=0)
    if not html:
        return []

    urls = set(
        re.findall(
            r'href="(/garde-meuble/ile-de-france/[^"]+/[^/]+/)"',
            html,
        )
    )

    dept_pages = sorted(
        set(
            re.findall(
                r'href="(/garde-meuble/ile-de-france/[^"]+-\d{2}/)"',
                html,
            )
        )
    )
    for dept_url in dept_pages:
        dept_html = fetch(f"https://www.unepieceenplus.com{dept_url}")
        if not dept_html:
            continue
        urls.update(
            re.findall(
                r'href="(/garde-meuble/ile-de-france/[^"]+/[^/]+/)"',
                dept_html,
            )
        )
    return sorted(f"https://www.unepieceenplus.com{path}" for path in urls)


def _parse_page(url: str, html: str) -> Centre | None:
    match = CENTRE_PATTERN.search(html)
    if not match:
        return None

    name, street, city, postal_code, lat, lon = match.groups()
    return Centre(
        brand=BRAND,
        name=html_lib.unescape(name).strip(),
        address=html_lib.unescape(street).strip(),
        city=html_lib.unescape(city).strip(),
        postal_code=postal_code.strip(),
        lat=float(lat),
        lon=float(lon),
        url=url,
    )


def collect() -> list[Centre]:
    urls = _discover_centre_urls()
    print(f"Une Pièce en Plus: {len(urls)} pages à parcourir", flush=True)

    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url, delay=0.25)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
        if index % 10 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Une Pièce en Plus: {len(centres)} centres collectés", flush=True)
    return centres
