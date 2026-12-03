"""Página: mapa del mundo con todos tus campos."""

import folium
import streamlit as st
from streamlit_folium import st_folium

import base_datos as bd
from cultivos import nombre_cultivo
from paginas.ayuda import explicar
from paginas.comun import link_google_maps, usuario


def mostrar():
    st.title("🗺️ Mapa de tus campos")
    explicar("mapa")
    campos = [c for c in bd.listar_campos(usuario()) if c["lat"] is not None]
    if not campos:
        st.info("Ningún campo tiene ubicación todavía. Marcala en **Campos y lotes**.")

    m = folium.Map(location=[-34.6, -64.0], zoom_start=4)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri", name="Satélite").add_to(m)
    folium.LayerControl().add_to(m)

    for c in campos:
        lotes = bd.listar_lotes(c["id"])
        detalle = "<br>".join(f"{l['nombre']}: {nombre_cultivo(l['cultivo'])} ({l['hectareas']:g} ha)" for l in lotes)
        popup = (f"<b>{c['nombre']}</b><br>{detalle}<br>"
                 f"<a href='{link_google_maps(c['lat'], c['lon'])}' target='_blank'>Abrir en Google Maps</a>")
        folium.Marker([c["lat"], c["lon"]], tooltip=c["nombre"], popup=popup,
                      icon=folium.Icon(color="green", icon="leaf")).add_to(m)

    if campos:  # acomoda el zoom para que se vean todos
        m.fit_bounds([[c["lat"], c["lon"]] for c in campos], max_zoom=14)

    st_folium(m, height=550, use_container_width=True, returned_objects=[])
