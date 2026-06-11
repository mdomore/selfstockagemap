import html as html_lib
import re

from .geocode import geocode, geocode_from_address
from .http import fetch
from .models import Centre

LISTING_URL = "https://www.contientplus.fr/box-stockage/"
BRAND = "ContientPlus"

ADDRESS_PATTERN = re.compile(
    r"(\d+\s+[Rr]ue[^;<'\"]{5,80}),?\s*(\d{5})\s+([A-Za-zÉÈÀÂêéèàûùïîöô\-'\s]+)"
)


def _centre_urls() -> list[str]:
    html = fetch(LISTING_URL, delay=0)
    if not html:
        return []
    links = set(
        f"https://www.contientplus.fr{path}"
        for path in re.findall(r'href="(/box-stockage/[^"]+)"', html)
    )
    return sorted(
        path
        for path in links
        if not path.rstrip("/").endswith("box-stockage")
    )


def _city_from_url(url: str) -> str:
    slug = url.rstrip("/").rsplit("/", 1)[-1]
    slug = re.sub(r"^location-box-stockage-", "", slug)
    slug = re.sub(r"^stockage-", "", slug)
    return slug.replace("-", " ").title()


def _parse_page(url: str, html: str) -> Centre | None:
    title = re.search(r"<title>([^<]+)</title>", html)
    name = html_lib.unescape(title.group(1).split("|")[0].strip()) if title else _city_from_url(url)

    text = html_lib.unescape(html)
    address_match = ADDRESS_PATTERN.search(text)
    if address_match:
        street, postal_code, city = address_match.groups()
        geo = geocode_from_address(street.strip(), postal_code.strip(), city.strip())
    else:
        city = _city_from_url(url)
        geo = geocode(f"{city} France")

    if not geo:
        return None
    lat, lon, _, geo_city, geo_postal = geo
    street = address_match.group(1).strip() if address_match else city
    return Centre(
        brand=BRAND,
        name=name,
        address=street,
        city=geo_city or (address_match.group(3).strip() if address_match else city),
        postal_code=geo_postal or (address_match.group(2) if address_match else ""),
        lat=lat,
        lon=lon,
        url=url,
    )


def collect() -> list[Centre]:
    urls = _centre_urls()
    print(f"ContientPlus: {len(urls)} pages à parcourir", flush=True)
    centres: list[Centre] = []
    seen: set[str] = set()
    for index, url in enumerate(urls, 1):
        html = fetch(url, delay=0.1)
        if not html:
            continue
        centre = _parse_page(url, html)
        if centre and centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
        if index % 20 == 0:
            print(f"  … {index}/{len(urls)} ({len(centres)} centres)", flush=True)
    print(f"ContientPlus: {len(centres)} centres collectés", flush=True)
    return centres
