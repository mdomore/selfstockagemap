import html as html_lib
import re

from ._sitemap import load_sitemap_urls
from .http import fetch
from .models import Centre

SITEMAP_URL = "https://lebonbox-france.fr/page-sitemap.xml"
BRAND = "LebonBox"


def _centre_urls() -> list[str]:
    urls = set()
    for loc in load_sitemap_urls(SITEMAP_URL):
        if "trouver-le-bon-box" in loc:
            urls.add(loc)
    urls.add("https://lebonbox-france.fr/garde-meuble-et-box-de-self-stockage-securise/")
    return sorted(urls)


def _parse_page(url: str, html: str) -> Centre | None:
    maps = re.search(
        r"maps\.google\.com/maps\?q=([0-9.]+)%2C\s*([0-9.]+)",
        html,
    )
    if not maps:
        maps = re.search(r'title="([0-9.]+),\s*([0-9.]+)"', html)
    if not maps:
        return None

    lat, lon = maps.groups()
    title = re.search(r"<title>([^<]+)</title>", html)
    name = html_lib.unescape(title.group(1).split("|")[0].strip()) if title else "LebonBox"
    city_match = re.search(r"Beauvais|beauvais", name + url)
    city = "Beauvais" if city_match else name
    return Centre(
        brand=BRAND,
        name=name,
        address="290 Rue de Clermont" if "beauvais" in url.lower() else city,
        city=city,
        postal_code="60000" if "beauvais" in url.lower() else "",
        lat=float(lat),
        lon=float(lon),
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"LebonBox: {len(urls)} pages à parcourir", flush=True)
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
    print(f"LebonBox: {len(centres)} centres collectés", flush=True)
    return centres
