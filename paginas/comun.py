"""Funciones chiquitas que usan varias páginas."""

import streamlit as st

import base_datos as bd
from cultivos import nombre_cultivo


def usuario():
    """La persona que entró a la app."""
    return st.session_state["usuario"]


def link_google_maps(lat, lon):
    return f"https://www.google.com/maps?q={lat},{lon}"


def elegir_lote(clave="lote"):
    """Muestra dos listas (campo y lote) y devuelve (campo, lote).
    Solo muestra los campos que la persona tiene permiso de ver."""
    campos = bd.listar_campos(usuario())
    if not campos:
        st.info("Todavía no hay campos. Creá uno en **Campos y lotes**.")
        return None, None
    campo = st.selectbox("Campo", campos, format_func=lambda c: c["nombre"], key=clave + "_campo")
    lotes = bd.listar_lotes(campo["id"])
    if not lotes:
        st.info("Este campo no tiene lotes. Agregá uno en **Campos y lotes**.")
        return campo, None
    lote = st.selectbox("Lote", lotes, key=clave + "_lote",
                        format_func=lambda l: f"{l['nombre']} — {nombre_cultivo(l['cultivo'])}")
    return campo, lote
