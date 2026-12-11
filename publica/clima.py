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


DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def fecha_linda(texto):
    """'2026-12-17' -> 'hoy', 'mañana' o 'miércoles 17/12'. Si no es una fecha, la deja igual."""
    try:
        d = date.fromisoformat(str(texto)[:10])
    except ValueError:
        return texto
    dias = (d - date.today()).days
    if dias == 0:
        return "hoy"
    if dias == 1:
        return "mañana"
    if dias == -1:
        return "ayer"
    if 0 < dias < 7:
        return f"{DIAS_SEMANA[d.weekday()]} {d:%d/%m}"
    return f"{d:%d/%m/%Y}"


def describir(codigo):
    return CODIGOS.get(codigo, "🌡️ —")


# Open-Meteo es gratis pero, si muchas apps le piden datos desde el mismo servidor
# (como pasa en Streamlit Cloud), a veces contesta "demasiados pedidos".
# Para que la app no se quede sin clima:
#   1. se intenta 3 veces, esperando un poquito entre cada intento;
#   2. si igual falla, se usa el último dato bueno que se guardó (si hay).
_ULTIMO_BUENO = {}


def pedir(url, parametros, timeout=20):
    """Le pide datos a Open-Meteo y devuelve el JSON (o el último que anduvo)."""
    import time
    clave = url + str(sorted(parametros.items()))
    error = "Open-Meteo no respondió"
    for intento in range(3):
        try:
            r = requests.get(url, params=parametros, timeout=timeout)
            datos = r.json()
            if r.status_code == 200 and not datos.get("error"):
                _ULTIMO_BUENO[clave] = datos
                return datos
            error = datos.get("reason", f"error {r.status_code}")
        except Exception as e:  # sin internet, tardó mucho, etc.
            error = str(e)
        time.sleep(1 + intento * 2)
    if clave in _ULTIMO_BUENO:
        return _ULTIMO_BUENO[clave]
    raise RuntimeError(error)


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
    datos = pedir(url, parametros)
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


@st.cache_data(ttl=600, show_spinner="Buscando el clima de ahora...")
def ahora(lat, lon):
    """Clima de este momento (se actualiza cada 10 minutos) + agua que pierden las plantas.
    ET0 = evapotranspiración: los mm de agua que el suelo y las plantas pierden por día
    (por el sol, el calor y el viento). Si llueve menos que eso, hay que regar la diferencia."""
    url = "https://api.open-meteo.com/v1/forecast"
    parametros = {
        "latitude": lat, "longitude": lon, "timezone": "auto", "past_days": 7, "forecast_days": 1,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,cloud_cover,"
                   "wind_speed_10m,wind_gusts_10m,wind_direction_10m,weather_code,is_day",
        "daily": "et0_fao_evapotranspiration,precipitation_sum,sunshine_duration,uv_index_max",
        "hourly": "soil_moisture_3_to_9cm,soil_temperature_6cm",
    }
    try:
        datos = pedir(url, parametros)
        if "current" not in datos:
            raise RuntimeError(datos.get("reason", "Open-Meteo no respondió"))
    except Exception:
        return ahora_respaldo(lat, lon)  # si Open-Meteo no anda, usamos el servicio de Noruega
    a, d, h = datos["current"], datos["daily"], datos["hourly"]
    # el dato de suelo de la última hora que ya pasó
    i = max(k for k, t in enumerate(h["time"]) if t <= a["time"])
    return {
        "hora": a["time"][-5:], "temp": a["temperature_2m"], "sensacion": a["apparent_temperature"],
        "humedad": a["relative_humidity_2m"], "lluvia": a["precipitation"], "nubes": a["cloud_cover"],
        "viento": a["wind_speed_10m"], "rafaga": a["wind_gusts_10m"],
        "direccion": a["wind_direction_10m"], "codigo": a["weather_code"], "es_de_dia": a["is_day"],
        "suelo_humedad": h["soil_moisture_3_to_9cm"][i], "suelo_temp": h["soil_temperature_6cm"][i],
        "et0_hoy": d["et0_fao_evapotranspiration"][-1], "uv": d["uv_index_max"][-1],
        "sol_horas": round((d["sunshine_duration"][-1] or 0) / 3600, 1),
        "et0_7dias": round(sum(x or 0 for x in d["et0_fao_evapotranspiration"][:-1]), 1),
        "lluvia_7dias": round(sum(x or 0 for x in d["precipitation_sum"][:-1]), 1),
        "fuente": "Open-Meteo",
    }


# Íconos del servicio noruego convertidos a los códigos de Open-Meteo (para usar describir()).
_SIMBOLOS = {"clearsky": 0, "fair": 1, "partlycloudy": 2, "cloudy": 3, "fog": 45, "lightrain": 61,
             "rain": 63, "heavyrain": 65, "lightrainshowers": 80, "rainshowers": 81,
             "heavyrainshowers": 82, "sleet": 66, "snow": 73, "heavysnow": 75, "lightsnow": 71}


def ahora_respaldo(lat, lon):
    """Clima de ahora desde MET Norway (servicio meteorológico de Noruega, gratis y sin clave).
    Da menos datos que Open-Meteo: lo que no tiene queda en None y la página lo muestra como '—'."""
    from datetime import datetime, timedelta as dt
    r = requests.get("https://api.met.no/weatherapi/locationforecast/2.0/compact",
                     params={"lat": round(lat, 4), "lon": round(lon, 4)},
                     headers={"User-Agent": "AgTech-campo/1.0"}, timeout=20)
    r.raise_for_status()
    p = r.json()["properties"]["timeseries"][0]
    x = p["data"]["instant"]["details"]
    sig = p["data"].get("next_1_hours", {})
    simbolo = sig.get("summary", {}).get("symbol_code", "").split("_")[0]
    hora_utc = datetime.fromisoformat(p["time"].replace("Z", "+00:00"))
    return {
        "hora": (hora_utc - dt(hours=3)).strftime("%H:%M"),  # hora de Argentina (UTC-3)
        "temp": x.get("air_temperature"), "sensacion": None,
        "humedad": x.get("relative_humidity"), "lluvia": sig.get("details", {}).get("precipitation_amount", 0),
        "nubes": x.get("cloud_area_fraction"),
        "viento": round(x.get("wind_speed", 0) * 3.6, 1),  # viene en metros por segundo
        "rafaga": round(x["wind_speed_of_gust"] * 3.6, 1) if "wind_speed_of_gust" in x else None,
        "direccion": x.get("wind_from_direction"), "codigo": _SIMBOLOS.get(simbolo), "es_de_dia": None,
        "suelo_humedad": None, "suelo_temp": None, "et0_hoy": None, "uv": None, "sol_horas": None,
        "et0_7dias": None, "lluvia_7dias": None, "fuente": "MET Norway (respaldo)",
    }


def rumbo(grados):
    """De dónde viene el viento, en palabras (Norte, Sudoeste, etc.)."""
    nombres = ["Norte", "Noreste", "Este", "Sudeste", "Sur", "Sudoeste", "Oeste", "Noroeste"]
    return nombres[round((grados or 0) / 45) % 8]


@st.cache_data(ttl=6 * 3600, show_spinner="Buscando el historial...")
def historial(lat, lon, desde, hasta):
    """Clima real día por día entre dos fechas (puede ser de años atrás)."""
    url = "https://archive-api.open-meteo.com/v1/archive"
    parametros = {
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "start_date": desde.isoformat(), "end_date": hasta.isoformat(),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
    }
    datos = pedir(url, parametros, timeout=30)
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


# ------------------------------------------------------------------
# Riesgos por CAMPO (no hace falta tener lotes cargados)
# ------------------------------------------------------------------
# Usa el clima HORA POR HORA de los últimos 3 días y los próximos 7.
# Las reglas son simples y conocidas por los técnicos (son orientativas,
# no reemplazan al ingeniero agrónomo):
#   - Peronóspora de la vid: regla "3-10" (10 mm de lluvia y más de 10 °C).
#   - Oídio de la vid: índice de Gubler (6 horas seguidas entre 21 y 30 °C).
#   - Botrytis de la vid: muchas horas húmedas con 15 a 25 °C.
#   - Repilo del olivo: hojas mojadas muchas horas con 10 a 20 °C.
#   - Lepra (antracnosis) del olivo: lluvia con 15 a 25 °C cerca de cosecha.
#   - Tuberculosis del olivo: heridas por helada o granizo + humedad.

RIESGOS = {
    "helada": ("❄️", "Helada", "Regá el día anterior, mantené el suelo limpio y prepará la defensa antihelada. "
                               "Al otro día revisá brotes y flores."),
    "granizo": ("🧊", "Tormenta con granizo", "Si tenés malla antigranizo, verificá que esté cerrada. Después de la "
                                              "tormenta revisá daños y aplicá un cúprico para cerrar heridas."),
    "viento": ("💨", "Viento fuerte / Zonda", "Regá antes (el Zonda deshidrata), no apliques productos y "
                                             "revisá espalderas, mallas y postes."),
    "peronospora": ("🍇", "Peronóspora (vid)", "Aplicá un preventivo (cobre o mancozeb) antes de la lluvia o dentro "
                                              "de las 48 h. Revisá manchas aceitosas en hojas."),
    "oidio": ("🍇", "Oídio (vid)", "Aplicá azufre o un antioídio. Revisá polvillo blanco en hojas y racimos."),
    "botrytis": ("🍇", "Botrytis (vid)", "Deshojá para que se ventilen los racimos y evitá heridas. "
                                         "Considerá un botryticida si el racimo está cerrando o madurando."),
    "repilo": ("🫒", "Repilo (olivo)", "Aplicá cobre (preventivo) y revisá manchas redondas 'ojo de pavo' en hojas."),
    "lepra": ("🫒", "Lepra / antracnosis (olivo)", "Aplicá cobre antes de las lluvias y, si es posible, adelantá "
                                                  "la cosecha de los lotes con frutos dañados."),
    "tuberculosis": ("🫒", "Tuberculosis (olivo)", "Hubo heridas por helada o granizo: aplicá cobre para cerrarlas y "
                                                  "no podes con tiempo húmedo."),
}


@st.cache_data(ttl=3600, show_spinner="Calculando riesgos...")
def clima_horario(lat, lon):
    url = "https://api.open-meteo.com/v1/forecast"
    parametros = {
        "latitude": lat, "longitude": lon, "timezone": "auto", "past_days": 3, "forecast_days": 7,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_gusts_10m,weather_code",
    }
    datos = pedir(url, parametros)
    if "hourly" not in datos:
        raise RuntimeError(datos.get("reason", "Open-Meteo no respondió"))
    h = datos["hourly"]
    return [{"hora": t, "dia": t[:10], "t": h["temperature_2m"][i], "hr": h["relative_humidity_2m"][i],
             "lluvia": h["precipitation"][i] or 0, "rafaga": h["wind_gusts_10m"][i], "codigo": h["weather_code"][i]}
            for i, t in enumerate(h["time"]) if h["temperature_2m"][i] is not None]


def riesgos_campo(lat, lon):
    """Lista de riesgos del campo: cada uno con clave, sev (alta/media), cuándo y detalle."""
    horas = clima_horario(lat, lon)
    hoy = date.today().isoformat()
    mes = mes_sur(date.today().month, lat)
    dias = {}
    for x in horas:
        dias.setdefault(x["dia"], []).append(x)
    resultado = []

    def agregar(clave, sev, cuando, detalle):
        resultado.append({"clave": clave, "sev": sev, "cuando": fecha_linda(cuando), "detalle": detalle})

    futuros = {d: hs for d, hs in dias.items() if d >= hoy}

    # Helada (próximos días)
    for d, hs in futuros.items():
        tmin = min(x["t"] for x in hs)
        if tmin <= 2:
            agregar("helada", "alta" if tmin <= 0 else "media", d, f"Mínima de {tmin:.1f} °C.")
            break

    # Granizo y viento
    for d, hs in futuros.items():
        if any(x["codigo"] in (96, 99) for x in hs):
            agregar("granizo", "alta", d, "El pronóstico marca tormenta con granizo.")
            break
    for d, hs in futuros.items():
        rafaga = max((x["rafaga"] or 0) for x in hs)
        if rafaga >= 60:
            seco = min(x["hr"] for x in hs) <= 20
            agregar("viento", "alta" if rafaga >= 80 else "media", d,
                    f"Ráfagas de {rafaga:.0f} km/h" + (" con aire muy seco (posible Zonda)." if seco else "."))
            break

    # Horas húmedas por día (lluvia o humedad muy alta)
    def humedas(hs, tmin, tmax):
        return sum(1 for x in hs if (x["lluvia"] > 0.1 or x["hr"] >= 90) and tmin <= x["t"] <= tmax)

    # --- Vid ---
    temporada_vid = mes in (10, 11, 12, 1, 2, 3)  # brotación a cosecha
    if temporada_vid:
        claves = sorted(dias)
        for i in range(len(claves) - 1):  # lluvia de 2 días seguidos
            d1, d2 = claves[i], claves[i + 1]
            lluvia = sum(x["lluvia"] for x in dias[d1] + dias[d2])
            tmedia = sum(x["t"] for x in dias[d1] + dias[d2]) / len(dias[d1] + dias[d2])
            if lluvia >= 10 and tmedia >= 10:
                agregar("peronospora", "alta" if lluvia >= 20 else "media", d1,
                        f"{lluvia:.0f} mm en 2 días con {tmedia:.0f} °C de media (regla 3-10).")
                break
        racha = 0
        for d in claves:  # índice de Gubler simplificado
            seguidas = mejor = 0
            for x in dias[d]:
                seguidas = seguidas + 1 if 21 <= x["t"] <= 30 else 0
                mejor = max(mejor, seguidas)
            racha = racha + 1 if mejor >= 6 else 0
            if racha >= 3:
                agregar("oidio", "alta", d, "3 días seguidos con 6 horas o más entre 21 y 30 °C.")
                break
        if mes in (12, 1, 2, 3):
            for d in claves:
                h = humedas(dias[d], 15, 25)
                if h >= 12:
                    agregar("botrytis", "alta" if h >= 18 else "media", d, f"{h} horas húmedas con 15 a 25 °C.")
                    break

    # --- Olivo ---
    for d in sorted(dias):
        h = humedas(dias[d], 10, 20)
        if h >= 10 and mes in (3, 4, 5, 6, 7, 8, 9, 10):
            agregar("repilo", "alta" if h >= 16 else "media", d, f"{h} horas con hoja mojada y 10 a 20 °C.")
            break
    if mes in (3, 4, 5, 6):  # frutos madurando
        for d in sorted(dias):
            lluvia = sum(x["lluvia"] for x in dias[d])
            tmedia = sum(x["t"] for x in dias[d]) / len(dias[d])
            if lluvia >= 5 and 15 <= tmedia <= 25:
                agregar("lepra", "alta" if lluvia >= 15 else "media", d,
                        f"{lluvia:.0f} mm con {tmedia:.0f} °C de media y frutos madurando.")
                break
    if any(r["clave"] in ("helada", "granizo") and r["sev"] == "alta" for r in resultado):
        agregar("tuberculosis", "media", "después del evento", "Las heridas de helada o granizo son la entrada de la bacteria.")

    return resultado
