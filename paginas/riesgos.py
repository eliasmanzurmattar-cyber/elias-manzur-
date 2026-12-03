"""Página: riesgos de clima y enfermedades de cada campo (olivo y vid)."""

import streamlit as st

import base_datos as bd
import clima
from cultivos import SEVERIDAD
from paginas.ayuda import QUE_ES, explicar, leyenda_colores
from paginas.comun import link_google_maps, usuario


def mostrar():
    st.title("⚠️ Riesgos por campo")
    st.caption("Helada, granizo, viento (Zonda) y enfermedades típicas del olivo y la vid, "
               "calculadas con el clima hora por hora de los últimos 3 días y los próximos 7. "
               "Son orientativas: ante la duda, consultá al ingeniero agrónomo.")
    explicar("riesgos")
    leyenda_colores()

    campos = [c for c in bd.listar_campos(usuario()) if c["lat"] is not None]
    if not campos:
        st.info("No hay campos con ubicación.")
        return

    for campo in campos:
        try:
            riesgos = clima.riesgos_campo(campo["lat"], campo["lon"])
        except Exception:
            st.warning(f"{campo['nombre']}: no se pudo traer el clima (¿sin internet?).")
            continue
        urgentes = sum(1 for r in riesgos if r["sev"] == "alta")
        icono = "🔴" if urgentes else ("🟠" if riesgos else "🟢")
        with st.expander(f"{icono} {campo['nombre']} — "
                         + (f"{len(riesgos)} riesgo(s)" if riesgos else "sin riesgos a la vista"),
                         expanded=bool(urgentes)):
            if not riesgos:
                st.success("Sin riesgos importantes para los próximos 7 días.")
            for r in riesgos:
                emoji, titulo, que_hacer = clima.RIESGOS[r["clave"]]
                st.markdown(f"**{emoji} {titulo}** · {SEVERIDAD[r['sev']]} · {r['cuando']}  \n"
                            f"❓ *Qué es:* {QUE_ES[r['clave']]}  \n"
                            f"📊 *Por qué avisa:* {r['detalle']}  \n👉 *Qué hacer:* {que_hacer}")
            st.markdown(f"[Ver en Google Maps ↗]({link_google_maps(campo['lat'], campo['lon'])})")
