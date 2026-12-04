"""Página de inicio: un resumen rápido del día."""

import streamlit as st

import base_datos as bd
import clima
from paginas.alertas import tarjeta, todas_las_alertas
from paginas.ayuda import explicar, leyenda_colores, primeros_pasos
from paginas.comun import tiene_ubicacion, usuario


def mostrar():
    st.title(f"🌱 Hola, {usuario()['nombre']}")
    explicar("inicio")
    campos = bd.listar_campos(usuario())
    if not campos:
        st.info("Para empezar, andá a **Campos y lotes** y creá tu primer campo.")
        return

    lotes = [l for c in campos for l in bd.listar_lotes(c["id"])]
    alertas = todas_las_alertas()
    urgentes = [a for a in alertas if a["sev"] == "alta"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Campos", len(campos), help="Fincas que podés ver.")
    c2.metric("Lotes", len(lotes), help="Partes de los campos con un cultivo cada una.")
    c3.metric("Hectáreas", f"{sum(c['hectareas'] or 0 for c in campos):g}",
              help="Suma aproximada de todos los campos (1 ha = 10.000 m²).")
    c4.metric("Alertas urgentes", len(urgentes), help="Avisos 🔴 de los lotes que hay que atender hoy.")

    # Riesgos de clima de cada campo (no necesitan lotes)
    st.subheader("⚠️ Riesgos de los próximos días")
    leyenda_colores()
    hay_riesgo = False
    for campo in campos:
        if not tiene_ubicacion(campo):
            continue
        try:
            riesgos = clima.riesgos_campo(campo["lat"], campo["lon"])
        except Exception:
            continue
        for r in [r for r in riesgos if r["sev"] == "alta"]:
            emoji, titulo, que_hacer = clima.RIESGOS[r["clave"]]
            st.error(f"**{emoji} {titulo}** en **{campo['nombre']}** · {r['cuando']}  \n👉 {que_hacer}")
            hay_riesgo = True
    if not hay_riesgo:
        st.success("🟢 Ningún riesgo urgente de clima en tus campos. Detalles en **Riesgos por campo**.")

    if urgentes:
        st.subheader("🚨 Lo más urgente en los lotes")
        for a in urgentes[:5]:
            tarjeta(a)

    primeros_pasos(usuario())
