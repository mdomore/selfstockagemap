import xml.etree.ElementTree as ET

from .http import fetch


def load_sitemap_urls(sitemap_url: str) -> list[str]:
    xml = fetch(sitemap_url, delay=0)
    if not xml:
        return []
    if xml.startswith("\ufeff"):
        xml = xml[1:]
    elif xml.startswith("ï»¿"):
        xml = xml[3:]
    root = ET.fromstring(xml)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return [
        (node.text or "")
        for node in root.findall("sm:url/sm:loc", ns)
        if node.text
    ]
