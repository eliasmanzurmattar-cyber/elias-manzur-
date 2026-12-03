"""Página: un campo EN VIVO — el clima de este momento y lo que ve el satélite."""

import pandas as pd
import streamlit as st

import base_datos as bd
import clima
import satelite
from paginas.ayuda import explicar
from paginas.comun import link_google_maps, usuario


def seccion_clima(campo):
    st.subheader("🌤️ El clima en este momento")
    try:
        a = clima.ahora(campo["lat"], campo["lon"])
    except Exception as error:
        st.error(f"No se pudo traer el clima (¿hay internet?): {error}")
        return
    st.caption(f"Dato de las {a['hora']} h (hora del campo). Se actualiza cada 10 minutos.")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Temperatura", f"{a['temp']:.0f} °C", help="Temperatura del aire a 2 metros del suelo.")
    k2.metric("Sensación", f"{a['sensacion']:.0f} °C",
              help="Lo que siente el cuerpo con el viento y la humedad.")
    k3.metric("Humedad del aire", f"{a['humedad']} %",
              help="Más de 80 % por varias horas favorece hongos. Menos de 20 % (Zonda) seca las plantas.")
    k4.metric("Cielo", clima.describir(a["codigo"]), help=f"Nubes: {a['nubes']} % del cielo cubierto.")

    k5, k6, k7, k8 = st.columns(4)
    k5.metric("Viento", f"{a['viento']:.0f} km/h", help=f"Viene del {clima.rumbo(a['direccion'])}.")
    k6.metric("Ráfagas", f"{a['rafaga']:.0f} km/h",
              help="El golpe de viento más fuerte. Más de 60 km/h puede romper cosas; con más de "
                   "15-20 km/h no conviene fumigar (el producto se vuela).")
    k7.metric("Lluvia ahora", f"{a['lluvia']} mm", help="Lo que llovió en la última hora.")
    k8.metric("Índice UV de hoy", f"{a['uv']:.0f}",
              help="Fuerza del sol. Más de 8 es muy alto: cuidado con la gente que trabaja al sol.")

    # Consejos automáticos según el clima de ahora
    consejos = []
    if a["rafaga"] >= 20:
        consejos.append("💨 Hay mucho viento: **no es buen momento para fumigar** (el producto se vuela).")
    elif a["lluvia"] == 0 and a["humedad"] < 85:
        consejos.append("✅ Viento suave y sin lluvia: buen momento para aplicar productos si hace falta.")
    if a["temp"] <= 2:
        consejos.append("❄️ Temperatura muy baja: cuidado con heladas esta noche.")
    if a["temp"] >= 35:
        consejos.append("🌡️ Mucho calor: regá temprano y evitá trabajos pesados al mediodía.")
    if a["humedad"] <= 20 and a["rafaga"] >= 30:
        consejos.append("🔥 Viento seco y fuerte (tipo Zonda): regá y no apliques nada.")
    for c in consejos:
        st.markdown(c)

    st.subheader("💧 El agua del campo")
    balance = a["lluvia_7dias"] - a["et0_7dias"]
    w1, w2, w3 = st.columns(3)
    w1.metric("Lluvia de los últimos 7 días", f"{a['lluvia_7dias']} mm")
    w2.metric("Agua que se perdió en 7 días", f"{a['et0_7dias']} mm",
              help="Evapotranspiración (ET0): el agua que el sol, el calor y el viento sacan del suelo "
                   "y de las plantas. Es una referencia para saber cuánto regar.")
    w3.metric("Balance", f"{balance:+.0f} mm", help="Lluvia menos agua perdida. Negativo = faltó agua.")
    if balance < -5:
        st.info(f"👉 En la última semana las plantas perdieron unos **{-balance:.0f} mm más** de lo que llovió "
                f"(≈ {-balance * 10:.0f} m³ por hectárea). Ese faltante tiene que venir del riego. "
                f"Hoy se pierden unos {a['et0_hoy']} mm.")
    else:
        st.success("👉 La lluvia de la semana alcanzó para cubrir lo que perdieron las plantas.")

    s1, s2 = st.columns(2)
    if a["suelo_humedad"] is not None:
        s1.metric("Humedad del suelo (3 a 9 cm)", f"{a['suelo_humedad'] * 100:.0f} %",
                  help="Estimada por un modelo del clima, no medida en tu campo. Menos de 10 % = suelo seco; "
                       "más de 35 % = suelo muy mojado. Con riego por goteo el suelo real puede estar distinto.")
    if a["suelo_temp"] is not None:
        s2.metric("Temperatura del suelo (6 cm)", f"{a['suelo_temp']:.0f} °C",
                  help="Las raíces arrancan a trabajar con el suelo arriba de unos 10-12 °C.")


def seccion_satelite(campo):
    st.subheader("🛰️ Lo que ve el satélite")
    with st.expander("¿Qué es esto? (leelo la primera vez)"):
        st.markdown(
            "- El satélite europeo **Sentinel-2** pasa por arriba del campo **cada 2 a 5 días** y saca una foto "
            "donde cada puntito es un cuadrado de **10 x 10 metros**. Es gratis.\n"
            "- Solo usamos las fotos **sin nubes**, por eso a veces la última tiene unos días.\n"
            "- **Color real:** como una foto desde un avión.\n"
            "- **Verdor (NDVI):** el satélite mide una luz que el ojo no ve (infrarrojo), que las hojas sanas "
            "reflejan mucho. Con eso se calcula el **NDVI**, un número de 0 a 1: "
            "🟥 rojo = suelo pelado, 🟨 amarillo = poca planta, 🟩 verde = plantas activas.\n"
            "- **Para qué sirve:** comparar partes del campo (si una zona está más roja que el resto, puede "
            "tener falta de riego, goteros tapados, plagas o plantas que faltan) y ver si el campo mejora o "
            "empeora con el tiempo.\n"
            "- El recuadro es **aproximado** (lo armamos con el punto y las hectáreas del campo).")

    try:
        lista = satelite.pasadas(campo["lat"], campo["lon"], campo["hectareas"])
    except Exception as error:
        st.error(f"No se pudo consultar el satélite (¿hay internet?): {error}")
        return
    if not lista:
        st.info("No hay fotos sin nubes en los últimos 4 meses.")
        return

    caja = satelite.recuadro(campo["lat"], campo["lon"], campo["hectareas"])
    elegida = st.selectbox("Foto del día", lista,
                           format_func=lambda p: f"{p['fecha'][8:]}/{p['fecha'][5:7]}/{p['fecha'][:4]}"
                                                 f"  (nubes {p['nubes']} %)")
    try:
        c1, c2 = st.columns(2)
        c1.image(satelite.imagen(elegida["id"], caja, "color"), caption="Color real",
                 width="stretch")
        c2.image(satelite.imagen(elegida["id"], caja, "ndvi"), caption="Verdor (NDVI): 🟥 poco · 🟩 mucho",
                 width="stretch")
        valor = satelite.ndvi_promedio(elegida["id"], caja)
    except Exception as error:
        st.error(f"No se pudo bajar la imagen: {error}")
        return
    color, frase = satelite.que_significa(valor)
    st.metric("Verdor promedio (NDVI)", f"{valor:.2f}",
              help="Promedio de todo el recuadro, incluyendo caminos y suelo entre filas.")
    st.markdown(f"{color} {frase}")

    # Cómo cambió el verdor en las últimas pasadas
    if st.toggle("📈 Ver cómo cambió el verdor en los últimos meses"):
        filas = []
        barra = st.progress(0.0, text="Calculando...")
        ultimas = lista[:12]
        for n, p in enumerate(ultimas):
            try:
                filas.append({"fecha": p["fecha"], "NDVI": round(satelite.ndvi_promedio(p["id"], caja), 3)})
            except Exception:
                pass
            barra.progress((n + 1) / len(ultimas), text="Calculando...")
        barra.empty()
        if filas:
            tabla = pd.DataFrame(filas).sort_values("fecha").set_index("fecha")
            st.line_chart(tabla)
            cambio = tabla["NDVI"].iloc[-1] - tabla["NDVI"].iloc[0]
            if cambio > 0.05:
                st.success("👉 El verdor viene **subiendo**: las plantas están más activas (normal en primavera).")
            elif cambio < -0.05:
                st.warning("👉 El verdor viene **bajando**. Puede ser normal (poda, cosecha, otoño) o un aviso "
                           "(falta de agua, plagas). Si no lo esperabas, andá a recorrer el campo.")
            else:
                st.info("👉 El verdor está **parejo**: sin cambios grandes.")


def mostrar():
    st.title("📡 Campo en vivo")
    explicar("en_vivo")
    campos = [c for c in bd.listar_campos(usuario()) if c["lat"] is not None]
    if not campos:
        st.info("Marcá la ubicación de un campo en **Campos y lotes** para verlo en vivo.")
        return
    campo = st.selectbox("¿Qué campo querés ver?", campos,
                         format_func=lambda c: f"{c['nombre']} ({c['hectareas'] or 0:g} ha)")
    st.markdown(f"[📍 Abrir en Google Maps ↗]({link_google_maps(campo['lat'], campo['lon'])})")
    pestana_clima, pestana_sat = st.tabs(["🌤️ Clima ahora", "🛰️ Satélite"])
    with pestana_clima:
        seccion_clima(campo)
    with pestana_sat:
        seccion_satelite(campo)
