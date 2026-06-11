import html as html_lib
import json
import re

from .geocode import geocode_from_address
from .http import fetch
from .models import Centre

HOME_URL = "https://stocker-ranger.fr/"
BRAND = "Stocker Ranger"


def _centre_urls() -> list[str]:
    html = fetch(HOME_URL, delay=0)
    if not html:
        return []
    return sorted(
        set(re.findall(r'href="(https://stocker-ranger\.fr/garde-meuble-[^"]+)"', html))
    )


def _parse_page(url: str, html: str) -> Centre | None:
    for match in re.finditer(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    ):
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict) or data.get("@type") != "SelfStorage":
            continue
        address = data.get("address", {})
        street = address.get("streetAddress", "")
        city = address.get("addressLocality", "")
        postal_code = address.get("postalCode", "")
        geo = geocode_from_address(street, postal_code, city)
        if not geo:
            return None
        lat, lon, _, geo_city, geo_postal = geo
        return Centre(
            brand=BRAND,
            name=data.get("name", street),
            address=street,
            city=geo_city or city,
            postal_code=geo_postal or postal_code,
            lat=lat,
            lon=lon,
            url=url,
        )

    title = re.search(r"<title>([^<]+)</title>", html)
    name = html_lib.unescape(title.group(1).split("|")[0].strip()) if title else url.rsplit("/", 1)[-1]
    slug = url.rsplit("/", 1)[-1].replace("garde-meuble-", "").replace("-", " ").title()
    geo = geocode_from_address("", "", f"{slug} France")
    if not geo:
        return None
    lat, lon, _, city, postal_code = geo
    return Centre(
        brand=BRAND,
        name=name,
        address="",
        city=city or slug,
        postal_code=postal_code,
        lat=lat,
        lon=lon,
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"Stocker Ranger: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    for url in urls:
        html = fetch(url, delay=0.2)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre:
            centres.append(centre)
    print(f"Stocker Ranger: {len(centres)} centres collectés", flush=True)
    return centres
