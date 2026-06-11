import json
from pathlib import Path

import folium
from folium.plugins import MarkerCluster

BRAND_COLORS = {
    "Homebox": "#e30613",
    "Shurgard": "#ff6600",
    "Une Pièce en Plus": "#00a651",
    "Annexx": "#0066cc",
    "Locakase": "#7b2cbf",
    "Selfstock": "#2a9d8f",
    "Mondialbox": "#e76f51",
    "À Chacun son Box": "#f4a261",
    "Stockerseul": "#ff7f00",
    "Okbox": "#264653",
    "Locabox": "#457b9d",
    "Leaderbox": "#1d3557",
    "Zebrabox": "#6a040f",
    "Abribox": "#8338ec",
    "LebonBox": "#fb5607",
    "Stocker Ranger": "#ff006e",
    "ContientPlus": "#3a86ff",
    "Autre (OSM)": "#6c757d",
}


def build_map(
    centres: list[dict],
    gaps: dict,
    output_path: Path,
) -> None:
    france_map = folium.Map(location=[46.6, 2.5], zoom_start=6, tiles="OpenStreetMap")

    brands_in_data = sorted({centre["brand"] for centre in centres})
    brand_groups: dict[str, folium.FeatureGroup] = {}
    for brand in brands_in_data:
        group = folium.FeatureGroup(name=brand, show=True)
        brand_groups[brand] = group
        france_map.add_child(group)

    for centre in centres:
        brand = centre["brand"]
        color = BRAND_COLORS.get(brand, "#666666")
        group = brand_groups[brand]
        popup = (
            f"<b>{centre['name']}</b><br>"
            f"{centre['address']}<br>"
            f"{centre['postal_code']} {centre['city']}<br>"
            f"<i>{brand}</i>"
        )
        folium.CircleMarker(
            location=[centre["lat"], centre["lon"]],
            radius=6,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.85,
            popup=folium.Popup(popup, max_width=280),
        ).add_to(group)

    gap_cluster = MarkerCluster(name="Villes >30 km sans box proche")
    france_map.add_child(gap_cluster)
    for city in gaps.get("underserved_cities", [])[:80]:
        popup = (
            f"<b>{city['nom']}</b> ({city['population']:,} hab.)<br>"
            f"Dépt. {city['departement']}<br>"
            f"Distance la plus proche : <b>{city['distance_km']} km</b><br>"
            f"Plus proche : {city.get('nearest_name') or '—'}"
        )
        folium.Marker(
            location=[city["lat"], city["lon"]],
            icon=folium.Icon(color="orange", icon="exclamation-sign"),
            popup=folium.Popup(popup, max_width=280),
        ).add_to(gap_cluster)

    summary_html = f"""
    <div style="position:fixed;top:12px;right:12px;z-index:9999;background:white;
                padding:14px 16px;border-radius:8px;box-shadow:0 2px 8px rgba(0,0,0,.2);
                font-family:system-ui,sans-serif;font-size:13px;max-width:280px;">
      <b>Box en location — France</b><br>
      {len(centres)} centres cartographiés<br>
      {len(gaps.get('underserved_cities', []))} villes &gt;{gaps.get('threshold_km', 30)} km<br>
      {len(brands_in_data)} enseignes<br>
      <span style="color:orange">!</span> Zones potentiellement sous-dotées
    </div>
    """
    france_map.get_root().html.add_child(folium.Element(summary_html))
    folium.LayerControl(collapsed=False).add_to(france_map)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    france_map.save(str(output_path))


def save_json(data: object, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
