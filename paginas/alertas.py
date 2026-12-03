"""Página: alertas de todos los lotes, con qué hacer en cada caso."""

import streamlit as st

import base_datos as bd
from clima import alertas_lote
from cultivos import ALERTAS, SEVERIDAD, nombre_cultivo
from paginas.ayuda import explicar, leyenda_colores
from paginas.comun import usuario

ORDEN = {"alta": 0, "media": 1, "info": 2}


def todas_las_alertas():
    """Junta las alertas de todos los lotes que la persona puede ver."""
    resultado = []
    for campo in bd.listar_campos(usuario()):
        for lote in bd.listar_lotes(campo["id"]):
            for a in alertas_lote(lote, campo, bd.listar_recorridas(lote["id"], 5, con_fotos=False)):
                resultado.append({**a, "campo": campo, "lote": lote})
    resultado.sort(key=lambda a: ORDEN[a["sev"]])
    return resultado


def tarjeta(a):
    titulo, icono, que_hacer = ALERTAS[a["tipo"]]
    lugar = f"{a['campo']['nombre']} › {a['lote']['nombre']} ({nombre_cultivo(a['lote']['cultivo'])})"
    with st.container(border=True):
        st.markdown(f"**{icono} {titulo}** — {SEVERIDAD[a['sev']]}  \n{lugar}")
        st.write(a["texto"])
        st.markdown(f"**Qué hacer:** {que_hacer}")


def mostrar():
    st.title("🚨 Alertas")
    st.caption("Se calculan con el pronóstico real (Open-Meteo) y con las recorridas que cargás.")
    explicar("alertas")
    leyenda_colores()
    if not any(bd.listar_lotes(c["id"]) for c in bd.listar_campos(usuario())):
        st.info("Todavía no hay lotes cargados, y estas alertas son **por lote** (dependen del cultivo). "
                "Cuando agregues lotes en **Campos y lotes** van a aparecer acá. Mientras tanto, los avisos "
                "de clima de cada campo están en **Riesgos por campo**.")
        return
    alertas = todas_las_alertas()
    if not alertas:
        st.success("Sin alertas. ¡Todo tranquilo! 🌱")
        return
    ver = st.radio("Mostrar", ["Todas", "Solo urgentes"], horizontal=True)
    for a in alertas:
        if ver == "Solo urgentes" and a["sev"] != "alta":
            continue
        tarjeta(a)
