import html as html_lib
import re

from .geocode import geocode_from_address
from .http import fetch
from .models import Centre

FINDER_URL = "https://www.resotainer.fr/trouver-votre-box"
BRAND = "Resotainer"
SKIP_SLUGS = {
    "actualites",
    "centre-d-aide",
    "commande",
    "connexion",
    "nos-agences",
    "trouver-votre-box",
    "ma-solution-de-stockage",
    "nos-tarifs",
    "recrutement",
    "occitanie",
    "ile-de-france",
    "auvergne-rhone-alpes",
    "nouvelle-aquitaine",
    "provence-alpes-cote-azur",
    "grand-est",
    "hauts-de-france",
    "normandie",
    "bretagne",
    "pays-de-la-loire",
    "bourgogne-franche-comte",
    "centre-val-de-loire",
}

ADDRESS_PATTERN = re.compile(
    r'"streetAddress":\s*"([^"]+)"[\s\S]*?'
    r'"addressLocality":\s*"([^"]+)"[\s\S]*?'
    r'"postalCode":\s*"([^"]+)"',
)


def _city_urls() -> list[str]:
    html = fetch(FINDER_URL, delay=0)
    if not html:
        return []
    slugs = set(re.findall(r'href="https://www\.resotainer\.fr/([a-z0-9\-]+)"', html))
    urls = []
    for slug in slugs:
        if slug in SKIP_SLUGS or "/" in slug:
            continue
        if "-" not in slug:
            continue
        urls.append(f"https://www.resotainer.fr/{slug}")
    return sorted(urls)


def _parse_page(url: str, html: str) -> Centre | None:
    match = ADDRESS_PATTERN.search(html)
    if not match:
        return None
    street, city, postal_code = match.groups()
    street = html_lib.unescape(street.strip())
    city = html_lib.unescape(city.strip())
    geo = geocode_from_address(street, postal_code, city)
    if not geo:
        return None
    lat, lon, _, geo_city, geo_postal = geo

    title = re.search(r"<title>([^<]+)</title>", html)
    name = html_lib.unescape(title.group(1).split("|")[0].strip()) if title else city
    return Centre(
        brand=BRAND,
        name=name,
        address=street,
        city=geo_city or city,
        postal_code=geo_postal or postal_code,
        lat=lat,
        lon=lon,
        url=url,
    )


def collect() -> list[Centre]:
    urls = _city_urls()
    print(f"Resotainer: {len(urls)} pages à parcourir", flush=True)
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
        if index % 20 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"Resotainer: {len(centres)} centres collectés", flush=True)
    return centres
