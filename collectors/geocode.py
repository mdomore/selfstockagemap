import subprocess
import time
from typing import Optional

from .http import SESSION, USER_AGENT

_cache: dict[str, Optional[tuple[float, float, str, str, str]]] = {}
_last_call = 0.0


def geocode(query: str) -> Optional[tuple[float, float, str, str, str]]:
    """Retourne (lat, lon, label, city, postal_code) ou None."""
    key = query.strip().lower()
    if not key:
        return None
    if key in _cache:
        return _cache[key]

    global _last_call
    elapsed = time.time() - _last_call
    if elapsed < 0.2:
        time.sleep(0.2 - elapsed)

    features = []
    try:
        response = SESSION.get(
            "https://api-adresse.data.gouv.fr/search/",
            params={"q": query, "limit": 1},
            timeout=20,
        )
        _last_call = time.time()
        response.raise_for_status()
        features = response.json().get("features", [])
    except Exception:
        try:
            import json
            from urllib.parse import quote

            url = (
                "https://api-adresse.data.gouv.fr/search/?q="
                f"{quote(query)}&limit=1"
            )
            raw = subprocess.run(
                ["curl", "-sL", "--max-time", "20", "-A", USER_AGENT, url],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            _last_call = time.time()
            features = json.loads(raw).get("features", [])
        except Exception:
            _cache[key] = None
            return None

    if not features:
        _cache[key] = None
        return None
    props = features[0]["properties"]
    lon, lat = features[0]["geometry"]["coordinates"]
    result = (
        float(lat),
        float(lon),
        props.get("label", query),
        props.get("city", ""),
        props.get("postcode", ""),
    )
    _cache[key] = result
    return result


def geocode_from_address(street: str, postal_code: str = "", city: str = "") -> Optional[tuple[float, float, str, str, str]]:
    parts = [street, postal_code, city, "France"]
    query = " ".join(part for part in parts if part)
    return geocode(query)


def postal_from_slug(url: str) -> str:
    match = re.search(r"-(\d{5})(?:/|$)", url)
    return match.group(1) if match else ""
