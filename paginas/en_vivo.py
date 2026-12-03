"""Página: un campo EN VIVO — el clima de este momento y lo que ve el satélite."""

import json

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

import base_datos as bd
import clima
import satelite
from paginas.ayuda import explicar
from paginas.comun import link_google_maps, usuario


def num(valor, unidad="", decimales=0):
    """Muestra un número con su unidad, o '—' si no hay dato."""
    if valor is None:
        return "—"
    return f"{valor:.{decimales}f}{unidad}"


def seccion_clima(campo):
    st.subheader("🌤️ El clima en este momento")
    try:
        a = clima.ahora(campo["lat"], campo["lon"])
    except Exception as error:
        st.error("No se pudo traer el clima ahora (los servicios del clima no respondieron). "
                 "Probá de nuevo en unos minutos con el botón 🔄.")
        st.caption(f"Detalle técnico: {error}")
        return
    st.caption(f"Dato de las {a['hora']} h (hora del campo) · Fuente: {a['fuente']} · "
               "Se actualiza cada 10 minutos.")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Temperatura", num(a["temp"], " °C"), help="Temperatura del aire a 2 metros del suelo.")
    k2.metric("Sensación", num(a["sensacion"], " °C"),
              help="Lo que siente el cuerpo con el viento y la humedad.")
    k3.metric("Humedad del aire", num(a["humedad"], " %"),
              help="Más de 80 % por varias horas favorece hongos. Menos de 20 % (Zonda) seca las plantas.")
    k4.metric("Cielo", clima.describir(a["codigo"]), help=f"Nubes: {num(a['nubes'], ' %')} del cielo cubierto.")

    k5, k6, k7, k8 = st.columns(4)
    k5.metric("Viento", num(a["viento"], " km/h"), help=f"Viene del {clima.rumbo(a['direccion'])}.")
    k6.metric("Ráfagas", num(a["rafaga"], " km/h"),
              help="El golpe de viento más fuerte. Más de 60 km/h puede romper cosas; con más de "
                   "15-20 km/h no conviene fumigar (el producto se vuela).")
    k7.metric("Lluvia ahora", num(a["lluvia"], " mm", 1), help="Lo que llueve en esta hora.")
    k8.metric("Índice UV de hoy", num(a["uv"]),
              help="Fuerza del sol. Más de 8 es muy alto: cuidado con la gente que trabaja al sol.")

    # Consejos automáticos según el clima de ahora
    temp, hum = a["temp"] or 0, a["humedad"] or 50
    viento = a["rafaga"] if a["rafaga"] is not None else (a["viento"] or 0) * 1.5
    lluvia = a["lluvia"] or 0
    consejos = []
    if viento >= 20:
        consejos.append("💨 Hay mucho viento: **no es buen momento para fumigar** (el producto se vuela).")
    elif lluvia == 0 and hum < 85:
        consejos.append("✅ Viento suave y sin lluvia: **buen momento para aplicar productos** si hace falta.")
    if temp <= 2:
        consejos.append("❄️ Temperatura muy baja: cuidado con heladas esta noche.")
    if temp >= 35:
        consejos.append("🌡️ Mucho calor: regá temprano y evitá trabajos pesados al mediodía.")
    if hum <= 20 and viento >= 30:
        consejos.append("🔥 Viento seco y fuerte (tipo Zonda): regá y no apliques nada.")
    for c in consejos:
        st.markdown(c)

    st.subheader("💧 El agua del campo")
    if a["et0_7dias"] is None:
        st.info("El servicio de respaldo no trae el cálculo de agua. Volvé a mirar en un rato.")
        return
    balance = a["lluvia_7dias"] - a["et0_7dias"]
    w1, w2, w3 = st.columns(3)
    w1.metric("Lluvia de los últimos 7 días", f"{a['lluvia_7dias']} mm")
    w2.metric("Agua que se perdió en 7 días", f"{a['et0_7dias']} mm",
              help="Evapotranspiración (ET0): el agua que el sol, el calor y el viento sacan del suelo "
                   "y de las plantas. Es una referencia para saber cuánto regar.")
    w3.metric("Balance", f"{balance:+.0f} mm", help="Lluvia menos agua perdida. Negativo = faltó agua.")
    if balance < -5:
        st.info(f"👉 En la última semana las plantas perdieron unos **{-balance:.0f} mm más** de lo que llovió "
                f"(≈ {-balance * 10:.0f} m³ de agua por hectárea). Ese faltante tiene que venir del riego. "
                f"Hoy se pierden unos {num(a['et0_hoy'], ' mm', 1)}.")
    else:
        st.success("👉 La lluvia de la semana alcanzó para cubrir lo que perdieron las plantas.")

    s1, s2 = st.columns(2)
    s1.metric("Humedad del suelo (3 a 9 cm)",
              num(a["suelo_humedad"] * 100 if a["suelo_humedad"] is not None else None, " %"),
              help="Estimada por un modelo del clima, no medida en tu campo. Menos de 10 % = suelo seco; "
                   "más de 35 % = suelo muy mojado. Con riego por goteo el suelo real puede estar distinto.")
    s2.metric("Temperatura del suelo (6 cm)", num(a["suelo_temp"], " °C"),
              help="Las raíces arrancan a trabajar con el suelo arriba de unos 10-12 °C.")


def mapa_satelite(campo, pasada, zona, opacidad):
    """Mapa con la foto satelital de alta resolución y, encima, el verdor (NDVI) del día elegido."""
    m = folium.Map(location=[campo["lat"], campo["lon"]], zoom_start=15, max_zoom=19, tiles=None)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri", name="Foto de alta resolución", max_zoom=19).add_to(m)
    if pasada and opacidad > 0:
        folium.TileLayer(tiles=satelite.url_capa_ndvi(pasada["id"]), attr="Sentinel-2 / Planetary Computer",
                         name=f"Verdor del {pasada['fecha']}", opacity=opacidad, max_native_zoom=15,
                         max_zoom=19, overlay=True).add_to(m)
    (o, s, e, n), geometria, es_real = zona
    contorno = [[lat, lon] for lon, lat in geometria["coordinates"][0]]
    folium.Polygon(contorno, color="#ffffff", weight=3, dash_array="6 6", fill=False,
                   tooltip="Borde del campo" if es_real else "Zona aproximada (dibujá el borde en Medir campos)"
                   ).add_to(m)
    folium.CircleMarker([campo["lat"], campo["lon"]], radius=6, color="#ffffff", fill=True,
                        fill_color="#2563eb", fill_opacity=1, tooltip=campo["nombre"]).add_to(m)
    folium.LayerControl().add_to(m)
    # Que el mapa arranque mostrando justo el campo, con un poco de margen alrededor
    margen_lat, margen_lon = (n - s) * 0.4, (e - o) * 0.4
    m.fit_bounds([[s - margen_lat, o - margen_lon], [n + margen_lat, e + margen_lon]])
    st_folium(m, height=480, use_container_width=True, returned_objects=[], key="mapa_vivo")


def seccion_satelite(campo):
    st.subheader("🛰️ Lo que ve el satélite")
    with st.expander("¿Qué es esto? (leelo la primera vez)"):
        st.markdown(
            "- **La foto de fondo** es de alta resolución (se ven las plantas una por una). "
            "No es de hoy: puede tener meses o algún año, sirve para ubicarse.\n"
            "- **El verdor (NDVI)** sí es reciente: lo mide el satélite europeo **Sentinel-2**, que pasa "
            "**cada 2 a 5 días**. Cada cuadradito de color es de **10 x 10 metros**. Es gratis.\n"
            "- El satélite mide una luz que el ojo no ve (infrarrojo), que las hojas sanas reflejan mucho. "
            "Con eso se calcula el NDVI: 🟥 rojo = suelo pelado, 🟨 amarillo = poca planta, "
            "🟩 verde = plantas activas.\n"
            "- **Para qué sirve:** si una zona del campo está más roja que el resto, puede tener falta de "
            "riego, goteros tapados, plagas o plantas que faltan. Andá a mirar esa parte.\n"
            "- Solo usamos días **sin nubes**, por eso el último puede tener unos días.\n"
            "- La línea blanca de puntos es el **borde del campo**. Si todavía no lo dibujaste, es un cuadrado "
            "aproximado: dibujalo en el menú **📐 Medir campos** y el análisis va a ser exacto.")

    try:
        lista = satelite.pasadas(campo["lat"], campo["lon"], campo["hectareas"])
    except Exception as error:
        st.error("No se pudo consultar el satélite. Probá de nuevo en unos minutos.")
        st.caption(f"Detalle técnico: {error}")
        lista = []

    zona = satelite.zona_del_campo(campo)
    geo_texto = json.dumps(zona[1])
    if not zona[2]:
        st.warning("📐 Este campo todavía no tiene el borde dibujado: el verdor se calcula en un cuadrado "
                   "aproximado. Dibujalo en el menú **Medir campos** para que sea exacto.")
    pasada = None
    if lista:
        c1, c2 = st.columns([2, 1])
        pasada = c1.selectbox("Día del satélite", lista,
                              format_func=lambda p: f"{p['fecha'][8:]}/{p['fecha'][5:7]}/{p['fecha'][:4]}"
                                                    f"  (nubes {p['nubes']} %)")
        opacidad = c2.slider("Cuánto se ve el verdor", 0.0, 1.0, 0.6, 0.1,
                             help="0 = solo la foto · 1 = solo el verdor. Movelo para comparar.")
    else:
        opacidad = 0
        st.info("No hay días sin nubes en los últimos 4 meses: se muestra solo la foto.")
    st.caption("Tocá ➕ / ➖ o usá dos dedos para acercar. El ícono de capas (arriba a la derecha) "
               "prende o apaga el verdor.")
    mapa_satelite(campo, pasada, zona, opacidad)
    st.caption("🟥 suelo pelado · 🟧 poca planta · 🟨 media · 🟩 plantas activas · 🌳 muy denso")

    if not pasada:
        return
    try:
        valor = satelite.ndvi_promedio(pasada["id"], geo_texto)
    except Exception:
        return
    color, frase = satelite.que_significa(valor)
    st.metric("Verdor promedio del campo (NDVI)", f"{valor:.2f}",
              help="Promedio de todo lo que está adentro del borde, incluyendo caminos y suelo entre filas. "
                   "Va de 0 a 1.")
    st.markdown(f"{color} {frase}")

    # Cómo cambió el verdor en las últimas pasadas
    if st.toggle("📈 Ver cómo cambió el verdor en los últimos meses"):
        filas = []
        barra = st.progress(0.0, text="Calculando...")
        ultimas = lista[:12]
        for n, p in enumerate(ultimas):
            try:
                filas.append({"fecha": p["fecha"], "NDVI": round(satelite.ndvi_promedio(p["id"], geo_texto), 3)})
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
    c1, c2 = st.columns([4, 1])
    campo = c1.selectbox("¿Qué campo querés ver?", campos,
                         format_func=lambda c: f"{c['nombre']} ({c['hectareas'] or 0:g} ha)")
    if c2.button("🔄 Actualizar", help="Vuelve a pedir el clima y las fotos."):
        clima.ahora.clear()
        satelite.pasadas.clear()
    st.markdown(f"[📍 Abrir en Google Maps ↗]({link_google_maps(campo['lat'], campo['lon'])})")
    pestana_clima, pestana_sat = st.tabs(["🌤️ Clima ahora", "🛰️ Satélite"])
    with pestana_clima:
        seccion_clima(campo)
    with pestana_sat:
        seccion_satelite(campo)
