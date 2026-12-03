"""Página: guías simples de cada cultivo."""

from datetime import date

import streamlit as st

from cultivos import GUIAS, PERFILES, nombre_cultivo
from paginas.ayuda import explicar

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def mostrar():
    st.title("📖 Guías de cultivo")
    explicar("guias")
    clave = st.selectbox("Cultivo", list(PERFILES), format_func=nombre_cultivo)
    p, g = PERFILES[clave], GUIAS[clave]

    st.subheader("Qué necesita")
    st.write(g["necesita"])

    if p["etapas"]:
        mes = date.today().month
        st.subheader("En qué etapa está (hemisferio sur)")
        st.success(f"En {MESES[mes - 1]}: **{p['etapas'][mes]}**")
        with st.expander("Ver todo el año"):
            for m in range(1, 13):
                st.write(f"**{MESES[m - 1].capitalize()}:** {p['etapas'][m]}")

    st.subheader("Riesgos del clima")
    st.write(f"- ❄️ Helada: hace daño desde **{p['helada_t']} °C**, sobre todo en "
             + ", ".join(MESES[m - 1] for m in p["helada_meses"]) + ".")
    st.write(f"- 🌡️ Calor: sufre desde **{p['calor']} °C**.")
    st.write(f"- 🏜️ Sequía: atención si llueven menos de **{p['seco30']} mm** en 30 días.")
    st.write(f"- 🍄 Hongo principal: **{p['hongo']['nombre']}** (con lluvia y {p['hongo']['t_min']}–{p['hongo']['t_max']} °C).")

    st.subheader("Plagas a vigilar")
    for plaga in p["plagas"]:
        st.write(f"- 🐛 {plaga}")

    if g["problemas"]:
        st.subheader("Cómo reconocer los problemas")
        for nombre, como in g["problemas"]:
            st.markdown(f"**{nombre}:** {como}")
