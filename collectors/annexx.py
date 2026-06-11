import re

from ._sitemap import load_sitemap_urls
from .http import fetch
from .models import Centre

SITEMAP_URL = "https://www.annexx.com/sitemap-pages.xml"
BRAND = "Annexx"

SITE_PATTERN = re.compile(
    r"coordonnees:\s*new google\.maps\.LatLng\(([0-9.-]+),\s*([0-9.-]+)\)"
    r"[\s\S]*?libelle:\s*'([^']+)'"
    r"[\s\S]*?adresse:\s*'([^']*)'"
    r"[\s\S]*?cp:\s*'([^']*)'"
    r"[\s\S]*?ville:\s*'([^']*)'",
    re.MULTILINE,
)


def _is_relevant_url(loc: str) -> bool:
    marker = "/box-garde-meuble/"
    if marker not in loc:
        return False
    suffix = loc.split(marker, 1)[1]
    parts = suffix.rstrip("/").split("/")
    if suffix.endswith(".php") and len(parts) in (1, 3):
        return True
    if not suffix.endswith(".php") and len(parts) == 2:
        return True
    return False


def _sitemap_urls() -> list[str]:
    return sorted(loc for loc in load_sitemap_urls(SITEMAP_URL) if _is_relevant_url(loc))


def _parse_page(url: str, html: str) -> list[Centre]:
    centres: list[Centre] = []
    for lat, lon, name, address, cp, city in SITE_PATTERN.findall(html):
        cp_clean = re.sub(r"\s+", "", cp)[:5]
        centres.append(
            Centre(
                brand=BRAND,
                name=name.strip(),
                address=address.strip(),
                city=city.strip(),
                postal_code=cp_clean,
                lat=float(lat),
                lon=float(lon),
                url=url,
            )
        )
    return centres


def collect() -> list[Centre]:
    urls = _sitemap_urls()
    print(f"Annexx: {len(urls)} pages à parcourir")

    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url, delay=0.2)
        if not html:
            continue
        for centre in _parse_page(url, html):
            if centre.key not in seen:
                seen.add(centre.key)
                centres.append(centre)
        if index % 15 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)")
    print(f"Annexx: {len(centres)} centres collectés")
    return centres
