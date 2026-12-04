"""Página: crear y editar campos (con su ubicación) y lotes."""

import folium
import streamlit as st
from streamlit_folium import st_folium

import base_datos as bd
from cultivos import PERFILES, RIEGOS, nombre_cultivo
from paginas.ayuda import explicar
from paginas.comun import SAN_JUAN, coordenadas_validas, link_google_maps, tiene_ubicacion, usuario


def mapa_para_ubicar(lat, lon, clave):
    """Mapa donde hacés clic para marcar el campo. Devuelve (lat, lon) del clic."""
    hay_punto = coordenadas_validas(lat, lon)
    # Si todavía no hay ubicación, el mapa arranca en San Juan
    centro = [float(lat), float(lon)] if hay_punto else SAN_JUAN
    m = folium.Map(location=centro, zoom_start=14 if hay_punto else 9)
    # Capa satelital (gratis, de Esri) para ver los lotes desde arriba.
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri", name="Satélite").add_to(m)
    folium.LayerControl().add_to(m)
    if hay_punto:
        folium.Marker(centro).add_to(m)
    resultado = st_folium(m, height=380, use_container_width=True, returned_objects=["last_clicked"], key=clave + "_mapa")
    clic = resultado.get("last_clicked") if resultado else None
    return (round(clic["lat"], 6), round(clic["lng"], 6)) if clic else None


def formulario_campo(campo=None):
    """Sirve para crear (campo=None) o editar un campo."""
    clave = f"c{campo['id']}" if campo else "nuevo"
    # Guardamos lat/lon en la "memoria" de la página (session_state)
    for eje in ("lat", "lon"):
        if clave + "_" + eje not in st.session_state:
            st.session_state[clave + "_" + eje] = campo[eje] if campo else None

    st.caption("📍 Hacé clic en el mapa donde está el campo, o escribí las coordenadas abajo.")
    clic = mapa_para_ubicar(st.session_state.get(clave + "_lat"), st.session_state.get(clave + "_lon"), clave)
    # Solo usamos el clic si es nuevo (el mapa repite el último clic en cada recarga).
    if clic and clic != st.session_state.get(clave + "_ultimo_clic"):
        st.session_state[clave + "_ultimo_clic"] = clic
        st.session_state[clave + "_lat"], st.session_state[clave + "_lon"] = clic
        st.rerun()

    nombre = st.text_input("Nombre del campo", value=campo["nombre"] if campo else "", key=clave + "_nombre")
    c1, c2 = st.columns(2)
    lat = c1.number_input("Latitud (sur = negativo)", min_value=-90.0, max_value=90.0,
                          format="%.6f", key=clave + "_lat")
    lon = c2.number_input("Longitud (oeste = negativo)", min_value=-180.0, max_value=180.0,
                          format="%.6f", key=clave + "_lon")
    hectareas = st.number_input("Hectáreas del campo (aproximadas)", min_value=0.0, step=1.0,
                                value=float(campo["hectareas"] or 0) if campo else 0.0, key=clave + "_ha")
    notas = st.text_area("Notas", value=campo["notas"] if campo else "", key=clave + "_notas")
    if coordenadas_validas(lat, lon):
        st.markdown(f"[Ver en Google Maps ↗]({link_google_maps(lat, lon)})")

    if st.button("💾 Guardar campo", key=clave + "_guardar", type="primary"):
        if not nombre.strip():
            st.error("Poné un nombre.")
        elif (lat is None) != (lon is None):
            st.error("Falta una de las dos coordenadas. Tocá el mapa donde está el campo y se completan solas.")
        else:
            bd.guardar_campo(nombre.strip(), lat, lon, notas, campo["id"] if campo else None, hectareas)
            for sufijo in ("_lat", "_lon", "_ultimo_clic", "_nombre", "_notas", "_ha"):
                st.session_state.pop(clave + sufijo, None)
            st.success("Guardado.")
            st.rerun()


def formulario_lote(campo, lote=None):
    clave = f"l{lote['id']}" if lote else f"nuevo_lote_{campo['id']}"
    with st.form(clave):
        nombre = st.text_input("Nombre del lote", value=lote["nombre"] if lote else "")
        claves = list(PERFILES)
        cultivo = st.selectbox("Cultivo", claves, format_func=nombre_cultivo,
                               index=claves.index(lote["cultivo"]) if lote else 0)
        variedad = st.text_input("Variedad (ej: Arbequina, Malbec)", value=lote["variedad"] if lote else "")
        hectareas = st.number_input("Hectáreas", min_value=0.0, step=0.5,
                                    value=float(lote["hectareas"]) if lote else 1.0)
        riegos = list(RIEGOS)
        riego = st.selectbox("Riego", riegos, format_func=RIEGOS.get,
                             index=riegos.index(lote["riego"]) if lote else 0)
        if st.form_submit_button("💾 Guardar lote", type="primary"):
            if not nombre.strip():
                st.error("Poné un nombre.")
            else:
                bd.guardar_lote(campo["id"], nombre.strip(), cultivo, variedad, hectareas, riego,
                                lote["id"] if lote else None)
                st.rerun()


def mostrar():
    st.title("🌾 Campos y lotes")
    explicar("campos")
    puede_editar = usuario()["puede_editar_campos"]
    if not puede_editar:
        st.info("Podés ver los campos, pero el dueño no te dio permiso para editarlos.")

    if puede_editar:
        with st.expander("➕ Agregar un campo nuevo"):
            formulario_campo()

    for campo in bd.listar_campos(usuario()):
        lotes = bd.listar_lotes(campo["id"])
        total = sum(l["hectareas"] or 0 for l in lotes)
        medido = bool(campo["borde"])
        st.subheader(f"{campo['nombre']}  ·  {campo['hectareas'] or 0:.1f} ha"
                     f"{'' if medido else ' aprox.'}  ·  {len(lotes)} lotes")
        if medido:
            st.caption(f"📐 Medido con el borde dibujado · perímetro {(campo['perimetro'] or 0) / 1000:.2f} km")
        else:
            st.caption("📐 Todavía sin borde: dibujalo en **Medir campos** para tener las hectáreas exactas.")
        if lotes:
            st.caption(f"Los lotes suman {total:g} ha.")
        elif puede_editar:
            st.caption("Todavía no tiene lotes: agregalos abajo con **➕ Agregar lote**.")
        if tiene_ubicacion(campo):
            st.markdown(f"📍 {campo['lat']}, {campo['lon']} — "
                        f"[Google Maps ↗]({link_google_maps(campo['lat'], campo['lon'])})")
        else:
            st.warning("Este campo no tiene ubicación: sin ubicación no hay clima ni alertas del tiempo.")

        for lote in lotes:
            texto = f"**{lote['nombre']}** — {nombre_cultivo(lote['cultivo'])}"
            if lote["variedad"]:
                texto += f" ({lote['variedad']})"
            texto += f" · {lote['hectareas']:g} ha · {RIEGOS.get(lote['riego'], '')}"
            st.markdown("- " + texto)
            if puede_editar:
                with st.expander(f"✏️ Editar lote {lote['nombre']}"):
                    formulario_lote(campo, lote)
                    if st.button("🗑️ Borrar este lote", key=f"borrar_l{lote['id']}"):
                        bd.borrar_lote(lote["id"])
                        st.rerun()

        if puede_editar:
            with st.expander(f"➕ Agregar lote a {campo['nombre']}"):
                formulario_lote(campo)
            with st.expander(f"✏️ Editar campo {campo['nombre']}"):
                formulario_campo(campo)
                if st.checkbox("Quiero borrar este campo con todos sus lotes", key=f"conf_{campo['id']}"):
                    if st.button("🗑️ Borrar campo", key=f"borrar_c{campo['id']}"):
                        bd.borrar_campo(campo["id"])
                        st.rerun()
        st.divider()
