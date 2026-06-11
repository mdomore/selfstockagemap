import re

from .http import fetch
from .models import Centre

SITES_URL = "https://www.zebrabox.fr/fr/sites"
BRAND = "Zebrabox"


def collect() -> list[Centre]:
    html = fetch(SITES_URL, delay=0)
    if not html:
        print("Zebrabox: page introuvable", flush=True)
        return []

    text = re.sub(r'\\"', '"', html)
    sites = re.findall(
        r'"title":"([^"]+)","latitude":"([0-9.]+)","longitude":"([0-9.]+)"',
        text,
    )
    print(f"Zebrabox: {len(sites)} centres trouvés", flush=True)

    centres: list[Centre] = []
    seen: set[str] = set()
    for name, lat, lon in sites:
        centre = Centre(
            brand=BRAND,
            name=f"Zebrabox {name}",
            address=name,
            city=name,
            postal_code="",
            lat=float(lat),
            lon=float(lon),
            url=SITES_URL,
        )
        if centre.key not in seen:
            seen.add(centre.key)
            centres.append(centre)
    print(f"Zebrabox: {len(centres)} centres collectés", flush=True)
    return centres
