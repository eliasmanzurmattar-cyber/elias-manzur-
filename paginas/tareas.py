"""Página: registro de tareas (riego, poda, fumigación, cosecha...) con su costo."""

from datetime import date

import streamlit as st

import base_datos as bd
from paginas.ayuda import explicar
from paginas.comun import usuario


def plata(numero):
    """1234.5 -> $ 1.234,50 (como se escribe en Argentina)"""
    return "$ " + f"{numero:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def mostrar():
    st.title("🧰 Registro de tareas")
    st.caption("Anotá cada trabajo con su costo: así tenés el historial y lo que se gastó en cada campo.")
    explicar("tareas")

    campos = bd.listar_campos(usuario())
    if not campos:
        st.info("Todavía no hay campos.")
        return
    campo = st.selectbox("Campo", campos, format_func=lambda c: c["nombre"])
    lotes = bd.listar_lotes(campo["id"])

    if usuario()["puede_cargar"]:
        with st.form("nueva_tarea", clear_on_submit=True):
            st.subheader("➕ Nueva tarea")
            c1, c2 = st.columns(2)
            tipo = c1.selectbox("¿Qué se hizo?", list(bd.TIPOS_TAREA), format_func=bd.TIPOS_TAREA.get)
            fecha = c2.date_input("Fecha", value=date.today(), format="DD/MM/YYYY")
            lote = st.selectbox("Lote (opcional)", [None] + lotes,
                                format_func=lambda l: "Todo el campo" if l is None else l["nombre"])
            detalle = st.text_input("Detalle (producto, dosis, horas, kilos cosechados...)")
            costo = st.number_input("Costo total en pesos", min_value=0.0, step=1000.0)
            if st.form_submit_button("💾 Guardar tarea", type="primary"):
                bd.guardar_tarea(campo["id"], lote["id"] if lote else None, fecha.isoformat(),
                                 tipo, detalle, costo, usuario()["nombre"])
                st.success("Tarea guardada.")
                st.rerun()

    st.subheader("📋 Historial")
    hoy = date.today()
    c1, c2 = st.columns(2)
    desde = c1.date_input("Desde", value=date(hoy.year, 1, 1), format="DD/MM/YYYY")
    hasta = c2.date_input("Hasta", value=hoy, format="DD/MM/YYYY")
    tareas = bd.listar_tareas(campo["id"], desde.isoformat(), hasta.isoformat())
    if not tareas:
        st.info("No hay tareas en esas fechas.")
        return

    total = sum(t["costo"] or 0 for t in tareas)
    st.metric("Gasto total del período", plata(total))
    por_tipo = {}
    for t in tareas:
        por_tipo[t["tipo"]] = por_tipo.get(t["tipo"], 0) + (t["costo"] or 0)
    st.write(" · ".join(f"{bd.TIPOS_TAREA.get(k, k)}: {plata(v)}" for k, v in por_tipo.items()))

    for t in tareas:
        texto = (f"**{t['fecha']}** · {bd.TIPOS_TAREA.get(t['tipo'], t['tipo'])} · "
                 f"{t['lote'] or 'todo el campo'} · {plata(t['costo'] or 0)} · {t['usuario']}")
        if t["detalle"]:
            texto += f"  \n{t['detalle']}"
        c1, c2 = st.columns([10, 1])
        c1.markdown(texto)
        if usuario()["es_dueno"] and c2.button("🗑️", key=f"borrar_t{t['id']}", help="Borrar esta tarea"):
            bd.borrar_tarea(t["id"])
            st.rerun()
