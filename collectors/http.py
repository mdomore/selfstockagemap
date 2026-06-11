import subprocess
import time
from typing import Optional

import certifi
import requests

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

SESSION = requests.Session()
SESSION.verify = certifi.where()
SESSION.headers.update(
    {
        "User-Agent": USER_AGENT,
        "Accept-Language": "fr-FR,fr;q=0.9",
    }
)

_last_request = 0.0


def _fetch_curl(url: str, timeout: int, *, user_agent: str | None = USER_AGENT) -> str:
    cmd = ["curl", "-sL", "--max-time", str(timeout)]
    if user_agent:
        cmd.extend(["-A", user_agent])
    cmd.extend(
        [
            "-H",
            "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "-H",
            "Accept-Language: fr-FR,fr;q=0.9",
            url,
        ]
    )
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return result.stdout


CURL_FIRST_DOMAINS = (
    "contientplus.fr",
    "resotainer.fr",
)


def _prefer_curl(url: str) -> bool:
    return any(domain in url for domain in CURL_FIRST_DOMAINS)


def fetch(url: str, delay: float = 0.15, timeout: int = 30) -> Optional[str]:
    global _last_request
    elapsed = time.time() - _last_request
    if elapsed < delay:
        time.sleep(delay - elapsed)
    if _prefer_curl(url):
        try:
            body = _fetch_curl(url, timeout, user_agent=None)
            _last_request = time.time()
            return body
        except subprocess.CalledProcessError as exc:
            print(f"  ! Erreur {url}: {exc}")
            return None
    try:
        response = SESSION.get(url, timeout=timeout)
        _last_request = time.time()
        response.raise_for_status()
        return response.text
    except requests.RequestException:
        try:
            body = _fetch_curl(url, timeout)
            _last_request = time.time()
            return body
        except subprocess.CalledProcessError as exc:
            print(f"  ! Erreur {url}: {exc}")
            return None
