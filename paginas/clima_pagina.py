"""Página: clima de ahora, pronóstico de 7 días e historial de cada campo."""

from datetime import date, timedelta

import pandas as pd
import streamlit as st

import base_datos as bd
import clima
from paginas.ayuda import explicar
from paginas.comun import usuario


def mostrar():
    st.title("⛅ Clima")
    explicar("clima")
    campos = [c for c in bd.listar_campos(usuario()) if c["lat"] is not None]
    if not campos:
        st.info("Marcá la ubicación de un campo en **Campos y lotes** para ver su clima.")
        return
    campo = st.selectbox("Campo", campos, format_func=lambda c: c["nombre"])

    try:
        c = clima.pronostico(campo["lat"], campo["lon"])
    except Exception as error:
        st.error(f"No se pudo traer el clima (¿hay internet?): {error}")
        return

    # --- Ahora ---
    a = c["actual"]
    st.subheader("Ahora")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Temperatura", f"{a['temp']} °C")
    k2.metric("Humedad", f"{a['humedad']} %", help="Agua en el aire. Muy alta por muchas horas = clima de hongos.")
    k3.metric("Viento", f"{a['viento']} km/h", help="Con más de 15-20 km/h no conviene fumigar.")
    k4.metric("Cielo", clima.describir(a["codigo"]))

    # --- Próximos 7 días ---
    st.subheader("Próximos 7 días")
    tabla = pd.DataFrame([{
        "Día": d["fecha"], "Cielo": clima.describir(d["codigo"]),
        "Máx °C": d["tmax"], "Mín °C": d["tmin"], "Lluvia mm": d["lluvia"],
        "Prob. lluvia %": d["prob"], "Ráfagas km/h": d["rafaga"],
    } for d in c["futuro"][:7]])
    st.dataframe(tabla, hide_index=True)
    st.caption("💡 Prob. lluvia = chance de que llueva ese día. Ráfagas = golpe de viento más fuerte del día "
               "(más de 60 km/h puede romper cosas). Para ver el clima de este minuto, andá a **Campo en vivo**.")

    # --- Lo que pasó ---
    st.subheader("Lo que pasó (últimos 3 meses)")
    pasado = pd.DataFrame(c["pasado"]).set_index("fecha")
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Lluvia 7 días", f"{pasado['lluvia'].iloc[-7:].sum():.0f} mm",
              help="1 mm = 1 litro por metro cuadrado = 10 m³ de agua por hectárea.")
    p2.metric("Lluvia 30 días", f"{pasado['lluvia'].iloc[-30:].sum():.0f} mm")
    p3.metric("Lluvia 3 meses", f"{pasado['lluvia'].sum():.0f} mm")
    p4.metric("Heladas en 30 días", int((pasado["tmin"].iloc[-30:] <= 0).sum()),
              help="Días en que la mínima bajó de 0 °C.")
    st.caption("Lluvia de cada día (mm)")
    st.bar_chart(pasado["lluvia"])
    st.caption("Temperaturas máxima y mínima (°C)")
    st.line_chart(pasado[["tmax", "tmin"]])

    # --- Historial de cualquier fecha ---
    st.subheader("Historial de otros años")
    hoy = date.today()
    desde, hasta = st.columns(2)
    d1 = desde.date_input("Desde", value=hoy - timedelta(days=365), format="DD/MM/YYYY")
    d2 = hasta.date_input("Hasta", value=hoy - timedelta(days=6), format="DD/MM/YYYY")
    if st.button("Ver historial"):
        try:
            h = pd.DataFrame(clima.historial(campo["lat"], campo["lon"], d1, d2)).set_index("fecha")
        except Exception as error:
            st.error(f"No se pudo traer el historial: {error}")
            return
        st.metric("Lluvia total en el período", f"{h['lluvia'].sum():.0f} mm")
        st.metric("Días con helada", int((h["tmin"] <= 0).sum()))
        st.bar_chart(h["lluvia"])
        st.line_chart(h[["tmax", "tmin"]])
