import html as html_lib
import re

from .geocode import geocode, geocode_from_address
from .http import fetch
from .models import Centre

LISTING_URL = "https://www.abribox.fr/nos-agences/"
BRAND = "Abribox"


def _centre_urls() -> list[str]:
    html = fetch(LISTING_URL, delay=0)
    if not html:
        return []
    return sorted(
        set(
            re.findall(
                r'href="(https://www\.abribox\.fr/nos-agences/[^"]+)"',
                html,
            )
        )
    )


def _parse_page(url: str, html: str) -> Centre | None:
    title = re.search(r"<title>([^<]+)</title>", html)
    name = html_lib.unescape(title.group(1).split("|")[0].strip()) if title else url.rsplit("/", 2)[-1]

    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", html))
    address_match = re.search(
        r"(\d+\s+rue[^<\n]{3,60}).{0,30}(\d{5})\s+([A-Za-zÉÈÀÂ\-'\s]+)",
        text,
        re.I,
    )
    if address_match:
        street, postal_code, city = address_match.groups()
    else:
        slug = url.rstrip("/").rsplit("/", 1)[-1].replace("abribox-", "").replace("-", " ")
        city = slug.title()
        street, postal_code = "", ""
        geo = geocode(f"{city} France")
        if not geo:
            return None
        lat, lon, _, geo_city, geo_postal = geo
        return Centre(
            brand=BRAND,
            name=name,
            address=city,
            city=geo_city or city,
            postal_code=geo_postal,
            lat=lat,
            lon=lon,
            url=url,
        )

    street, postal_code, city = address_match.groups()
    city = city.strip().split("\n")[0].strip()
    geo = geocode_from_address(street.strip(), postal_code.strip(), city.strip().title())
    if not geo:
        return None
    lat, lon, label, geo_city, geo_postal = geo
    return Centre(
        brand=BRAND,
        name=name,
        address=street.strip(),
        city=geo_city or city.strip().title(),
        postal_code=geo_postal or postal_code.strip(),
        lat=lat,
        lon=lon,
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Abribox: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    for url in urls:
        html = fetch(url)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre:
            centres.append(centre)
    print(f"Abribox: {len(centres)} centres collectés", flush=True)
    return centres
