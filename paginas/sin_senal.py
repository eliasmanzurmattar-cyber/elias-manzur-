"""Página: preparar el celular para cargar recorridas y tareas SIN SEÑAL,
y dejar el ícono de AgTech en la pantalla de inicio del iPhone."""

import base64
import json

import streamlit as st

import base_datos as bd
from cultivos import nombre_cultivo
from paginas.ayuda import explicar
from paginas.comun import usuario

# La "mini app" que funciona sin señal vive en GitHub Pages (carpeta docs/ del repositorio).
MINI_APP = "https://eliasmanzurmattar-cyber.github.io/elias-manzur-/"
APP_COMPLETA = "https://agtech-manzur.streamlit.app"


def link_personal():
    """Arma el link con los campos y lotes de ESTA persona (sin el PIN)."""
    campos = []
    for c in bd.listar_campos(usuario()):
        campos.append({"id": c["id"], "n": c["nombre"],
                       "l": [{"id": l["id"], "n": f"{l['nombre']} ({nombre_cultivo(l['cultivo'])})"}
                             for l in bd.listar_lotes(c["id"])]})
    datos = {"u": usuario()["nombre"], "app": APP_COMPLETA, "campos": campos}
    codigo = base64.urlsafe_b64encode(json.dumps(datos, ensure_ascii=False).encode()).decode().rstrip("=")
    # Va en el link mismo: así el ícono del iPhone ya sabe tus campos aunque no haya señal.
    return MINI_APP + "?c=" + codigo


def mostrar():
    st.title("📲 Usar sin señal")
    explicar("sin_senal")
    st.write("En el campo muchas veces no hay datos. Con esto, cada persona puede cargar **recorridas y "
             "tareas en el celular sin señal**: quedan guardadas en el teléfono y **se suben solas** "
             "cuando vuelve la señal y abrís el ícono.")

    st.subheader("Paso 1 — Abrí tu link en el celular")
    st.link_button("📲 Abrir AgTech sin señal", link_personal(), type="primary")
    st.caption("Tocalo desde el celular (en el iPhone, con Safari). La primera vez te pide tu PIN.")

    st.subheader("Paso 2 — Dejá el ícono en la pantalla de inicio")
    st.markdown("**iPhone:** en Safari tocá el botón **Compartir** (el cuadrado con la flecha hacia arriba) › "
                "**Agregar a inicio** › **Agregar**.  \n"
                "**Android:** en Chrome tocá los **3 puntitos** › **Agregar a la pantalla principal**.")
    st.info("Desde ese ícono podés cargar sin señal y también abrir la app completa. "
            "Si agregás campos o lotes nuevos, volvé a tocar el botón del Paso 1 para actualizar la lista.")

    st.subheader("¿Cómo sé que se subió?")
    st.write("En el ícono dice cuántas cargas quedan **pendientes**. Cuando llega a 0, ya están en la app "
             "(aparecen en Recorridas y Tareas con la nota *“cargada sin señal”*).")
    if not bd.url_nube():
        st.warning("Esto funciona con la app publicada en internet (no con la de la compu sola).")
