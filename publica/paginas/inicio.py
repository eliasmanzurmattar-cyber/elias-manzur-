"""Página de inicio: un resumen rápido del día."""

import streamlit as st

import base_datos as bd
import clima
from paginas.alertas import tarjeta, todas_las_alertas
from paginas.ayuda import explicar, leyenda_colores, primeros_pasos
from paginas.comun import tiene_ubicacion, usuario


def clima_de_hoy(campos):
    """Una tarjetita por campo: cómo está el tiempo hoy y si va a llover en los próximos días."""
    con_ubicacion = [c for c in campos if tiene_ubicacion(c)]
    if not con_ubicacion:
        return
    st.subheader("⛅ El tiempo hoy")
    columnas = st.columns(min(len(con_ubicacion), 3))
    for i, campo in enumerate(con_ubicacion):
        with columnas[i % len(columnas)].container(border=True):
            try:
                p = clima.pronostico(campo["lat"], campo["lon"])
            except Exception:
                st.caption(f"**{campo['nombre']}**: no se pudo traer el clima ahora.")
                continue
            hoy = p["futuro"][0] if p["futuro"] else None
            actual = p["actual"]
            st.markdown(f"**{campo['nombre']}**  \n{clima.describir(actual['codigo'] if actual['codigo'] is not None else (hoy or {}).get('codigo'))}")
            if actual["temp"] is not None:
                st.markdown(f"🌡️ Ahora **{actual['temp']:.0f} °C**"
                            + (f" · mín {hoy['tmin']:.0f} / máx {hoy['tmax']:.0f} °C" if hoy else ""))
            proximos = p["futuro"][:3]
            lluvia = sum(d["lluvia"] for d in proximos)
            if lluvia >= 1:
                st.markdown(f"🌧️ Lluvia en 3 días: **{lluvia:.0f} mm**")
            else:
                st.markdown("☀️ Sin lluvia en los próximos 3 días")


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

    clima_de_hoy(campos)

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
