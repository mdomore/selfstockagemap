import html as html_lib
import re

from ._sitemap import load_sitemap_urls
from .http import fetch
from .models import Centre

SITEMAP_URL = "https://www.locakase.fr/sitemap.xml"
HUB_URLS = [
    "https://www.locakase.fr/garde-meubles-en-france",
    "https://www.locakase.fr/garde-meuble-en-france",
]
EXTRA_URLS = [
    "https://www.locakase.fr/location-box-garde-meubles-self-stockage-beauvais-60155",
]
BRAND = "Locakase"
LINK_PATTERN = re.compile(
    r'href="(https://www\.locakase\.fr/(?:location-box-garde-meubles-self-stockage-[^"]+|location-box-self-stockage-[^"]+))"',
    re.I,
)


def _is_city_page(url: str) -> bool:
    if any(x in url for x in ("quelle-taille", "contact", "mentions", "blog")):
        return False
    url = url.rstrip("/")
    return bool(
        re.search(
            r"/(?:location-box-garde-meubles-self-stockage-|location-box-self-stockage-|box-stockage-)[^/]+-\d{5}$",
            url,
        )
        or re.search(r"/stockage-[^/]+-\d{5}$", url)
    )


def _discover_urls() -> list[str]:
    urls = set()
    for loc in load_sitemap_urls(SITEMAP_URL):
        if _is_city_page(loc):
            urls.add(loc.rstrip("/"))

    for hub in HUB_URLS:
        html = fetch(hub, delay=0)
        if not html:
            continue
        for match in LINK_PATTERN.findall(html):
            if _is_city_page(match):
                urls.add(match.rstrip("/"))

        for region_url in re.findall(
            r'href="(https://www\.locakase\.fr/garde-meubles-en-france/[^"]+)"',
            html,
        ):
            region_html = fetch(region_url, delay=0.1)
            if not region_html:
                continue
            for match in LINK_PATTERN.findall(region_html):
                if _is_city_page(match):
                    urls.add(match.rstrip("/"))

    urls.update(EXTRA_URLS)
    return sorted(urls)


def _city_name_from_url(url: str) -> str:
    slug = url.rstrip("/").rsplit("/", 1)[-1]
    slug = re.sub(r"-\d{5}$", "", slug)
    slug = re.sub(r"^(location-box-garde-meubles-self-stockage-|location-box-self-stockage-)", "", slug)
    return slug.replace("-", " ").title()


def _parse_page(url: str, html: str) -> Centre | None:
    center = re.search(r"center:\s*\[([0-9.]+),\s*([0-9.]+)\]", html)
    if center:
        lon, lat = center.groups()
    else:
        marker = re.search(r"setLngLat\(\[([0-9.]+),\s*([0-9.]+)\]\)", html)
        if not marker:
            return None
        lon, lat = marker.groups()

    title = re.search(r"<title>([^<]+)</title>", html)
    name = html_lib.unescape(title.group(1).split("|")[0].strip()) if title else _city_name_from_url(url)
    postal_match = re.search(r"-(\d{5})$", url.rstrip("/"))
    postal_code = postal_match.group(1) if postal_match else ""

    city = _city_name_from_url(url)
    return Centre(
        brand=BRAND,
        name=name,
        address=city,
        city=city,
        postal_code=postal_code,
        lat=float(lat),
        lon=float(lon),
        url=url,
    )


def collect() -> list[Centre]:
    urls = _discover_urls()
    print(f"Locakase: {len(urls)} pages à parcourir", flush=True)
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
        if index % 40 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Locakase: {len(centres)} centres collectés", flush=True)
    return centres
