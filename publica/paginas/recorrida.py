"""Página: carga guiada de una recorrida, paso a paso, con fotos."""

from datetime import date

import streamlit as st

import base_datos as bd
import ia
from clima import fecha_linda
from cultivos import ESTADOS, SINTOMAS, nombre_cultivo
from paginas.ayuda import explicar
from paginas.comun import elegir_lote, usuario


def mostrar():
    st.title("📝 Cargar recorrida")
    st.caption("Contá cómo viste el lote hoy. Son 4 pasos cortos.")
    explicar("recorrida")

    st.subheader("1. ¿Qué lote recorriste?")
    campo, lote = elegir_lote("recorrida")
    if not lote:
        return
    ronda = st.session_state.get("recorrida_ronda", 0)  # cambia después de guardar: deja todo en blanco
    k = f"_{ronda}"
    if st.session_state.pop("recorrida_guardada", False):
        st.success("¡Recorrida guardada! Mirá **Alertas de lotes** para ver si hay algo que hacer. "
                   "Abajo quedó en **Recorridas anteriores**.")
    fecha = st.date_input("Fecha", value=date.today(), format="DD/MM/YYYY", key="fecha" + k)

    st.subheader("2. ¿Cómo lo viste?")
    estado = st.radio("Estado general", list(ESTADOS), format_func=ESTADOS.get, index=3, horizontal=True,
                      key="estado" + k)
    sintomas = st.multiselect("¿Viste alguno de estos problemas?", list(SINTOMAS), format_func=SINTOMAS.get,
                              key="sintomas" + k)

    st.subheader("3. Lluvia y notas")
    lluvia = st.number_input("¿Cuánto marcó el pluviómetro? (mm, dejalo en 0 si no llovió)",
                             min_value=0.0, step=1.0, key="lluvia" + k)
    notas = st.text_area("Notas (lo que quieras anotar)", key="notas" + k)

    st.subheader("4. Fotos (opcional)")
    fotos = st.file_uploader("Subí fotos del lote", type=["jpg", "jpeg", "png", "webp"],
                             accept_multiple_files=True, key="fotos" + k)
    camara = None
    if st.toggle("📷 Sacar una foto con la cámara", key="camara_si" + k):
        camara = st.camera_input("Foto", key="camara" + k)
    todas = [f.getvalue() for f in fotos or []] + ([camara.getvalue()] if camara else [])

    # Lectura de la foto con IA (si la persona tiene permiso y hay clave)
    lectura = st.session_state.get("lectura_ia", "")
    if todas and usuario()["puede_usar_ia"] and ia.hay_ia():  # en la app pública no hay IA
        if st.button("🤖 Que la IA lea la primera foto"):
            with st.spinner("La IA está mirando la foto..."):
                lectura = ia.leer_foto(todas[0], nombre_cultivo(lote["cultivo"]))
                st.session_state["lectura_ia"] = lectura
    if lectura:
        st.info(lectura)

    if st.button("✅ Guardar recorrida", type="primary"):
        # Las fotos se guardan (achicadas) adentro de la base de datos
        bd.guardar_recorrida(lote["id"], fecha.isoformat(), usuario()["nombre"],
                             estado, sintomas, lluvia or None, notas, lectura, fotos=todas)
        st.session_state.pop("lectura_ia", None)
        st.session_state["recorrida_ronda"] = ronda + 1
        st.session_state["recorrida_guardada"] = True
        st.rerun()

    st.divider()
    st.subheader(f"Recorridas anteriores de {lote['nombre']}")
    for r in bd.listar_recorridas(lote["id"], 20):
        with st.expander(f"{fecha_linda(r['fecha'])} · {ESTADOS.get(r['estado'], '')} · {r['usuario']}"):
            if r["sintomas"]:
                st.write("Problemas: " + ", ".join(SINTOMAS.get(s, s) for s in r["sintomas"]))
            if r["lluvia_mm"]:
                st.write(f"Lluvia: {r['lluvia_mm']:g} mm")
            if r["notas"]:
                st.write(r["notas"])
            if r["lectura_ia"]:
                st.info(r["lectura_ia"])
            if r["fotos"]:
                st.image(r["fotos"], width=200)
            if usuario()["puede_editar_campos"] and st.button("🗑️ Borrar", key=f"borrar_r{r['id']}"):
                bd.borrar_recorrida(r["id"])
                st.rerun()
