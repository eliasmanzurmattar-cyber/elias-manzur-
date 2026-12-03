"""
clima.py
--------
Trae el pronóstico y el historial del clima desde Open-Meteo
(https://open-meteo.com), que es GRATIS y no pide clave.
También calcula las alertas de cada lote.
"""

from datetime import date, timedelta

import requests
import streamlit as st

from cultivos import PERFILES, SINTOMAS

# Hace que Python use los certificados de seguridad de Windows para las
# páginas https (si no, en algunas compus falla con "CERTIFICATE_VERIFY_FAILED").
try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

# Qué significa cada código de clima que manda Open-Meteo.
CODIGOS = {
    0: "☀️ Despejado", 1: "🌤️ Casi despejado", 2: "⛅ Parcialmente nublado", 3: "☁️ Nublado",
    45: "🌫️ Niebla", 48: "🌫️ Niebla con escarcha", 51: "🌦️ Llovizna débil", 53: "🌦️ Llovizna",
    55: "🌧️ Llovizna fuerte", 61: "🌧️ Lluvia débil", 63: "🌧️ Lluvia", 65: "🌧️ Lluvia fuerte",
    66: "🌧️ Lluvia helada", 67: "🌧️ Lluvia helada", 71: "🌨️ Nieve débil", 73: "🌨️ Nieve",
    75: "❄️ Nieve fuerte", 77: "🌨️ Granizo fino", 80: "🌦️ Chaparrones", 81: "🌧️ Chaparrones",
    82: "⛈️ Chaparrones fuertes", 85: "🌨️ Nevadas", 86: "❄️ Nevadas fuertes", 95: "⛈️ Tormenta",
    96: "⛈️ Tormenta con granizo", 99: "⛈️ Tormenta con granizo fuerte",
}


def describir(codigo):
    return CODIGOS.get(codigo, "🌡️ —")


# @st.cache_data guarda la respuesta 1 hora, así no le pedimos lo mismo
# a Open-Meteo cada vez que tocás un botón.
@st.cache_data(ttl=3600, show_spinner="Buscando el clima...")
def pronostico(lat, lon):
    """Clima de ahora + últimos 92 días + próximos 7 días."""
    url = "https://api.open-meteo.com/v1/forecast"
    parametros = {
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "past_days": 92, "forecast_days": 8,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                 "precipitation_probability_max,wind_gusts_10m_max",
    }
    datos = requests.get(url, params=parametros, timeout=20).json()
    if "daily" not in datos:
        raise RuntimeError(datos.get("reason", "Open-Meteo no respondió"))

    d = datos["daily"]
    dias = []
    for i, fecha in enumerate(d["time"]):
        dias.append({
            "fecha": fecha,
            "codigo": d["weather_code"][i],
            "tmax": d["temperature_2m_max"][i],
            "tmin": d["temperature_2m_min"][i],
            "lluvia": d["precipitation_sum"][i] or 0,
            "prob": d["precipitation_probability_max"][i],
            "rafaga": d["wind_gusts_10m_max"][i],
        })
    hoy = date.today().isoformat()
    a = datos.get("current", {})
    return {
        "actual": {"temp": a.get("temperature_2m"), "humedad": a.get("relative_humidity_2m"),
                   "viento": a.get("wind_speed_10m"), "codigo": a.get("weather_code")},
        "pasado": [x for x in dias if x["fecha"] < hoy],   # lo que ya pasó
        "futuro": [x for x in dias if x["fecha"] >= hoy],  # hoy y lo que viene
    }


@st.cache_data(ttl=6 * 3600, show_spinner="Buscando el historial...")
def historial(lat, lon, desde, hasta):
    """Clima real día por día entre dos fechas (puede ser de años atrás)."""
    url = "https://archive-api.open-meteo.com/v1/archive"
    parametros = {
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "start_date": desde.isoformat(), "end_date": hasta.isoformat(),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
    }
    datos = requests.get(url, params=parametros, timeout=30).json()
    if "daily" not in datos:
        raise RuntimeError(datos.get("reason", "Open-Meteo no respondió"))
    d = datos["daily"]
    return [{"fecha": f, "tmax": d["temperature_2m_max"][i], "tmin": d["temperature_2m_min"][i],
             "lluvia": d["precipitation_sum"][i] or 0} for i, f in enumerate(d["time"])]


def mes_sur(mes, lat):
    """Los perfiles usan meses del hemisferio sur. En el norte las
    estaciones van al revés, así que corremos el mes 6 lugares."""
    if lat is not None and lat > 0:
        return (mes + 5) % 12 + 1
    return mes


def alertas_lote(lote, campo, recorridas):
    """Devuelve una lista de alertas para un lote.
    Cada alerta es un diccionario: tipo, sev (alta/media/info) y texto."""
    p = PERFILES.get(lote["cultivo"], PERFILES["otro"])
    alertas = []

    # --- 1) Lo que cargaste en la última recorrida ---
    ultima = recorridas[0] if recorridas else None
    if ultima is None or (date.today() - date.fromisoformat(ultima["fecha"])).days > 15:
        alertas.append({"tipo": "sin_datos", "sev": "info",
                        "texto": "No hay recorridas en los últimos 15 días."})
    if ultima and (date.today() - date.fromisoformat(ultima["fecha"])).days <= 21:
        s = ultima["sintomas"]
        if "bichos" in s:
            alertas.append({"tipo": "plaga", "sev": "alta",
                            "texto": f"En la recorrida del {ultima['fecha']} viste bichos. "
                                     f"En este cultivo suelen ser: {', '.join(p['plagas'])}."})
        if "granizo" in s:
            alertas.append({"tipo": "granizo", "sev": "alta", "texto": "Cargaste daño por granizo o viento."})
        if "charcos" in s:
            alertas.append({"tipo": "agua_exceso", "sev": "media", "texto": "Cargaste charcos o agua estancada."})
        if "marchitas" in s:
            alertas.append({"tipo": "agua_falta", "sev": "media", "texto": "Cargaste hojas secas o caídas."})
        otros = [SINTOMAS[x] for x in s if x in ("amarillas", "manchas", "frutos", "ramas")]
        if otros or (ultima["estado"] or 5) <= 2:
            alertas.append({"tipo": "plantas", "sev": "media",
                            "texto": "Síntomas cargados: " + (", ".join(otros) or "el lote está mal") + "."})

    # --- 2) Lo que dice el clima (solo si el campo tiene ubicación) ---
    if campo.get("lat") is None or campo.get("lon") is None:
        return alertas
    try:
        c = pronostico(campo["lat"], campo["lon"])
    except Exception:
        return alertas  # sin internet: mostramos solo lo cargado a mano

    semana = c["futuro"][:7]
    mes = mes_sur(date.today().month, campo["lat"])

    # Helada
    frios = [x for x in semana if x["tmin"] is not None and x["tmin"] <= p["helada_t"] + 1]
    if frios:
        peor = min(frios, key=lambda x: x["tmin"])
        sensible = mes in p["helada_meses"]
        sev = "alta" if (sensible and peor["tmin"] <= p["helada_t"]) else "media"
        extra = " ¡Es una etapa sensible para este cultivo!" if sensible else ""
        alertas.append({"tipo": "helada", "sev": sev,
                        "texto": f"Mínima de {peor['tmin']} °C el {peor['fecha']}.{extra}"})

    # Calor
    calientes = [x for x in semana if x["tmax"] is not None and x["tmax"] >= p["calor"]]
    if calientes:
        peor = max(calientes, key=lambda x: x["tmax"])
        sev = "alta" if peor["tmax"] >= p["calor"] + 3 else "media"
        alertas.append({"tipo": "calor", "sev": sev, "texto": f"Máxima de {peor['tmax']} °C el {peor['fecha']}."})

    # Mucha lluvia en los próximos 3 días
    lluvia3 = sum(x["lluvia"] for x in semana[:3])
    if lluvia3 >= 40:
        alertas.append({"tipo": "agua_exceso", "sev": "alta" if lluvia3 >= 80 else "media",
                        "texto": f"Se esperan unos {lluvia3:.0f} mm en los próximos 3 días."})

    # Granizo (códigos de tormenta con granizo) o viento fuerte
    granizo = [x["fecha"] for x in semana if x["codigo"] in (77, 96, 99)]
    if granizo:
        alertas.append({"tipo": "granizo", "sev": "media",
                        "texto": "Tormenta con posible granizo: " + ", ".join(granizo) + "."})
    ventosos = [x for x in semana if x["rafaga"] is not None and x["rafaga"] >= 70]
    if ventosos:
        alertas.append({"tipo": "granizo", "sev": "media",
                        "texto": f"Ráfagas de {ventosos[0]['rafaga']:.0f} km/h el {ventosos[0]['fecha']}."})

    # Sequía: poca lluvia en los últimos 30 días y poca lluvia en camino
    lluvia30 = sum(x["lluvia"] for x in c["pasado"][-30:])
    lluvia_semana = sum(x["lluvia"] for x in semana)
    if lluvia30 < p["seco30"] and lluvia_semana < 10:
        if lote["riego"] == "secano":
            alertas.append({"tipo": "agua_falta", "sev": "alta",
                            "texto": f"Llovieron solo {lluvia30:.0f} mm en 30 días y no se espera lluvia."})
        else:
            alertas.append({"tipo": "agua_falta", "sev": "info",
                            "texto": f"Llovieron {lluvia30:.0f} mm en 30 días: el lote depende del riego."})

    # Hongos: lluvia + temperatura templada
    h = p["hongo"]
    templados = [x for x in semana if x["tmax"] is not None and h["t_min"] <= (x["tmax"] + x["tmin"]) / 2 <= h["t_max"]]
    if lluvia_semana >= h["lluvia"] and len(templados) >= 3:
        alertas.append({"tipo": "hongos", "sev": "media",
                        "texto": f"Lluvia ({lluvia_semana:.0f} mm) y temperaturas templadas: riesgo de {h['nombre']}."})

    # Plagas: con calor sostenido los bichos se multiplican
    tibios = [x for x in semana if x["tmax"] is not None and x["tmax"] >= 25]
    if len(tibios) >= 4 and not any(a["tipo"] == "plaga" for a in alertas):
        alertas.append({"tipo": "plaga", "sev": "info",
                        "texto": "Semana cálida: buen momento para revisar " + ", ".join(p["plagas"][:3]) + "."})

    return alertas
