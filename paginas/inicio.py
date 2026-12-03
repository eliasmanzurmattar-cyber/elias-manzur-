"""Página de inicio: un resumen rápido."""

import streamlit as st

import base_datos as bd
from paginas.alertas import tarjeta, todas_las_alertas
from paginas.comun import usuario


def mostrar():
    st.title(f"🌱 Hola, {usuario()['nombre']}")
    campos = bd.listar_campos(usuario())
    if not campos:
        st.info("Para empezar, andá a **Campos y lotes** y creá tu primer campo.")
        return

    lotes = [l for c in campos for l in bd.listar_lotes(c["id"])]
    alertas = todas_las_alertas()
    urgentes = [a for a in alertas if a["sev"] == "alta"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Campos", len(campos))
    c2.metric("Lotes", len(lotes))
    c3.metric("Hectáreas", f"{sum(l['hectareas'] or 0 for l in lotes):g}")
    c4.metric("Alertas urgentes", len(urgentes))

    st.subheader("Lo más urgente")
    if urgentes:
        for a in urgentes[:5]:
            tarjeta(a)
    else:
        st.success("No hay nada urgente. Revisá la página **Alertas** para ver los avisos.")
