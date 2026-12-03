"""
Página: MEDIR CAMPOS
--------------------
Dibujás el borde del campo tocando puntos sobre la foto satelital. Los puntos
se unen con una línea punteada y la app calcula sola las hectáreas y el perímetro.

Cómo funciona por dentro: cada toque en el mapa vuelve a Python (st_folium nos
dice dónde tocaste) y lo agregamos a una lista guardada en st.session_state.
"""

import folium
import streamlit as st
from streamlit_folium import st_folium

import base_datos as bd
import satelite
from paginas.ayuda import explicar
from paginas.comun import usuario

ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


def texto_metros(metros):
    return f"{metros / 1000:.2f} km" if metros >= 1000 else f"{metros:.0f} m"


def mostrar():
    st.title("📐 Medir campos")
    explicar("medir")
    campos = [c for c in bd.listar_campos(usuario()) if c["lat"] is not None]
    if not campos:
        st.info("Primero marcá la ubicación del campo en **Campos y lotes**.")
        return
    campo = st.selectbox("¿Qué campo querés medir?", campos, format_func=lambda c: c["nombre"])
    clave = f"puntos_{campo['id']}"
    # La primera vez arrancamos con el borde que ya estaba guardado (si hay)
    if clave not in st.session_state:
        st.session_state[clave] = satelite.puntos_del_borde(campo)
    puntos = st.session_state[clave]

    if campo["borde"]:
        st.success(f"✅ Este campo ya tiene el borde guardado: **{campo['hectareas']:.1f} ha** y "
                   f"**{texto_metros(campo['perimetro'] or 0)}** de perímetro. Podés corregirlo abajo.")

    puede = usuario()["puede_editar_campos"]
    if puede:
        st.markdown("**Cómo se hace:** acercá el mapa hasta ver bien el campo y **tocá cada esquina** del "
                    "alambrado, una por una, dando la vuelta. Los puntos se unen solos con una línea punteada. "
                    "No hace falta tocar el primero de nuevo: el último se une con el primero.")
    else:
        st.info("Podés ver el borde, pero el dueño no te dio permiso para cambiarlo.")

    # --- El mapa: la foto se arma una sola vez; los puntos van en una capa aparte
    # (así el mapa no se mueve ni se aleja cada vez que tocás).
    m = folium.Map(location=[campo["lat"], campo["lon"]], zoom_start=16, max_zoom=20, tiles=None)
    folium.TileLayer(tiles=ESRI, attr="Esri", max_zoom=20, max_native_zoom=19).add_to(m)

    capa = folium.FeatureGroup(name="borde")
    if len(puntos) >= 3:
        folium.Polygon(puntos, color="#facc15", weight=3, dash_array="8 8",
                       fill=True, fill_color="#facc15", fill_opacity=0.15).add_to(capa)
    elif len(puntos) == 2:
        folium.PolyLine(puntos, color="#facc15", weight=3, dash_array="8 8").add_to(capa)
    for i, p in enumerate(puntos):
        folium.CircleMarker(p, radius=6, color="#ffffff", weight=2, fill=True, fill_opacity=1,
                            fill_color="#16a34a" if i == 0 else "#facc15",
                            tooltip="Primer punto" if i == 0 else f"Punto {i + 1}").add_to(capa)
    folium.CircleMarker([campo["lat"], campo["lon"]], radius=4, color="#2563eb", fill=True,
                        tooltip="Ubicación guardada del campo").add_to(capa)

    resultado = st_folium(m, feature_group_to_add=capa, height=520, use_container_width=True,
                          returned_objects=["last_clicked"], key=f"mapa_medir_{campo['id']}")

    # --- ¿Tocó el mapa? Agregamos el punto (solo si es un toque nuevo)
    clic = (resultado or {}).get("last_clicked")
    if puede and clic:
        nuevo = (round(clic["lat"], 7), round(clic["lng"], 7))
        if nuevo != st.session_state.get(clave + "_ultimo"):
            st.session_state[clave + "_ultimo"] = nuevo
            puntos.append(nuevo)
            st.rerun()

    # --- Resultado de la medición
    hectareas, perimetro = satelite.medir(puntos)
    c1, c2, c3 = st.columns(3)
    c1.metric("Puntos marcados", len(puntos))
    c2.metric("Superficie", f"{hectareas:.2f} ha" if len(puntos) >= 3 else "—",
              help="1 hectárea = 10.000 m² (un cuadrado de 100 x 100 metros).")
    c3.metric("Perímetro", texto_metros(perimetro) if len(puntos) >= 3 else "—",
              help="El largo total del borde: sirve para calcular alambrado, cortinas de árboles, etc.")
    if 0 < len(puntos) < 3:
        st.caption("Marcá al menos 3 puntos para que se pueda calcular la superficie.")

    if not puede:
        return
    b1, b2, b3 = st.columns(3)
    if b1.button("↩️ Borrar el último punto", disabled=not puntos, use_container_width=True):
        puntos.pop()
        st.rerun()
    if b2.button("🧽 Empezar de nuevo", disabled=not puntos, use_container_width=True):
        st.session_state[clave] = []
        st.rerun()
    if b3.button("💾 Guardar el borde", type="primary", disabled=len(puntos) < 3, use_container_width=True):
        bd.guardar_borde(campo["id"], satelite.borde_a_texto(puntos), round(hectareas, 2), round(perimetro))
        st.session_state.pop(clave, None)  # la próxima vez se lee lo guardado
        st.success(f"Guardado: {hectareas:.1f} ha y {texto_metros(perimetro)} de perímetro. "
                   "Ahora el satélite analiza solo lo que está adentro del borde.")
        st.balloons()
    if campo["borde"] and st.checkbox("Quiero borrar el borde guardado de este campo"):
        if st.button("🗑️ Borrar borde"):
            bd.guardar_borde(campo["id"], "", campo["hectareas"], 0)
            st.session_state.pop(clave, None)
            st.rerun()

    with st.expander("💡 Consejos para medir bien"):
        st.markdown(
            "- Acercá bastante el mapa (con los dedos o con ➕) antes de tocar: así el punto cae justo en la esquina.\n"
            "- Si el borde es curvo, poné más puntos en la curva.\n"
            "- Si te equivocaste, usá **↩️ Borrar el último punto**.\n"
            "- La medición tiene un error chico (unos pocos metros), suficiente para el trabajo del campo.\n"
            "- Si el campo tiene partes separadas, dibujá la más grande o creá un campo para cada parte.")
