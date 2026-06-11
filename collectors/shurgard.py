from ._parsers import parse_shurgard_page
from ._sitemap import load_sitemap_urls
from .http import fetch
from .models import Centre

SITEMAP_URL = "https://www.shurgard.com/sitemap.xml"
BRAND = "Shurgard"


def _centre_urls() -> list[str]:
    urls = []
    for loc in load_sitemap_urls(SITEMAP_URL):
        if "/fr-fr/garde-meuble/" not in loc or "/reviews" in loc:
            continue
        suffix = loc.split("/fr-fr/garde-meuble/")[-1].strip("/")
        if len(suffix.split("/")) == 2:
            urls.append(loc)
    return sorted(set(urls))


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Shurgard: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url)
        if not html:
            continue
        centre = parse_shurgard_page(url, html, BRAND)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
        if index % 25 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Shurgard: {len(centres)} centres collectés", flush=True)
    return centres
