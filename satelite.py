"""
satelite.py — imágenes satelitales GRATIS de cada campo
------------------------------------------------------
Usa el satélite europeo Sentinel-2, que pasa por arriba de cada campo cada
2 a 5 días y saca fotos con píxeles de 10 x 10 metros. Las fotos las ofrece
gratis (sin cuenta ni clave) el "Planetary Computer" de Microsoft.

Además de la foto normal ("color real") calculamos el NDVI, que es un número
que dice qué tan verde y activa está la vegetación:

    NDVI = (infrarrojo - rojo) / (infrarrojo + rojo)

Las hojas sanas reflejan mucho infrarrojo (que el ojo no ve) y absorben
el rojo, así que el NDVI sube cuando hay plantas vigorosas.
"""

import math
from datetime import date, timedelta

import requests
import streamlit as st

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
DATOS = "https://planetarycomputer.microsoft.com/api/data/v1/item"
NDVI = "(B08-B04)/(B08+B04)"  # B08 = infrarrojo cercano, B04 = rojo


def recuadro(lat, lon, hectareas):
    """Un cuadrado alrededor del punto del campo, del tamaño de sus hectáreas
    (como no tenemos el borde exacto, es aproximado). Devuelve [oeste, sur, este, norte]."""
    lado_m = math.sqrt((hectareas or 25) * 10_000) * 1.3  # un poco más grande, para ver alrededor
    medio = lado_m / 2
    dlat = medio / 111_320
    dlon = medio / (111_320 * math.cos(math.radians(lat)))
    return [lon - dlon, lat - dlat, lon + dlon, lat + dlat]


@st.cache_data(ttl=6 * 3600, show_spinner="Buscando fotos del satélite...")
def pasadas(lat, lon, hectareas, dias=120, nubes_max=20):
    """Las pasadas del satélite sin nubes de los últimos `dias`, de la más nueva a la más vieja."""
    caja = recuadro(lat, lon, hectareas)
    desde = (date.today() - timedelta(days=dias)).isoformat()
    r = requests.post(STAC, timeout=60, json={
        "collections": ["sentinel-2-l2a"], "bbox": caja,
        "datetime": f"{desde}/{date.today().isoformat()}",
        "query": {"eo:cloud_cover": {"lt": nubes_max}},
        "sortby": [{"field": "datetime", "direction": "desc"}], "limit": 40,
    })
    r.raise_for_status()
    vistas, resultado = set(), []
    for f in r.json()["features"]:
        dia = f["properties"]["datetime"][:10]
        if dia in vistas:  # a veces el mismo día aparece dos veces (dos "cuadros" del satélite)
            continue
        vistas.add(dia)
        resultado.append({"id": f["id"], "fecha": dia, "nubes": round(f["properties"]["eo:cloud_cover"])})
    return resultado


@st.cache_data(ttl=24 * 3600, show_spinner="Bajando la imagen...")
def imagen(item_id, caja, tipo="color"):
    """Devuelve la imagen PNG (en bytes) del recuadro: 'color' (como una foto) o 'ndvi' (verdor)."""
    url = f"{DATOS}/bbox/{caja[0]},{caja[1]},{caja[2]},{caja[3]}/500x500.png"
    if tipo == "ndvi":
        p = {"collection": "sentinel-2-l2a", "item": item_id, "expression": NDVI,
             "asset_as_band": "true", "rescale": "-0.1,0.9", "colormap_name": "rdylgn"}
    else:
        p = {"collection": "sentinel-2-l2a", "item": item_id, "assets": ["B04", "B03", "B02"],
             "rescale": "0,3500", "color_formula": "gamma RGB 1.4"}
    r = requests.get(url, params=p, timeout=60)
    r.raise_for_status()
    return r.content


def url_capa_ndvi(item_id):
    """Dirección de los 'mosaicos' del verdor, para ponerlos encima del mapa (como Google Maps)."""
    return (f"{DATOS}/tiles/WebMercatorQuad/{{z}}/{{x}}/{{y}}@1x.png?collection=sentinel-2-l2a"
            f"&item={item_id}&expression=%28B08-B04%29%2F%28B08%2BB04%29&asset_as_band=true"
            f"&rescale=-0.1,0.9&colormap_name=rdylgn")


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def ndvi_promedio(item_id, caja):
    """NDVI promedio del recuadro en una pasada (un número entre -1 y 1)."""
    o, s, e, n = caja
    zona = {"type": "Feature", "properties": {},
            "geometry": {"type": "Polygon", "coordinates": [[[o, s], [e, s], [e, n], [o, n], [o, s]]]}}
    r = requests.post(f"{DATOS}/statistics", timeout=60, json=zona,
                      params={"collection": "sentinel-2-l2a", "item": item_id,
                              "expression": NDVI, "asset_as_band": "true"})
    r.raise_for_status()
    datos = next(iter(r.json()["properties"]["statistics"].values()))
    return datos["mean"]


def que_significa(ndvi):
    """Explica un NDVI en palabras simples: (color, frase)."""
    if ndvi is None:
        return "⚪", "Sin dato"
    if ndvi < 0.15:
        return "🟤", "Casi sin plantas: suelo desnudo, camino o plantas muy chicas o en reposo."
    if ndvi < 0.3:
        return "🟠", "Poca vegetación verde: plantas ralas, en reposo (invierno) o con algún problema."
    if ndvi < 0.5:
        return "🟡", "Vegetación media: normal en olivos y viñas con suelo pelado entre filas."
    if ndvi < 0.7:
        return "🟢", "Buena vegetación: plantas activas y con buen follaje."
    return "🌳", "Vegetación muy densa y vigorosa."
