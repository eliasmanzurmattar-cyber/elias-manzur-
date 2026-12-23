#!/usr/bin/env python3
"""AgTech: GitHub baja el pronóstico (7 días) y el historial (92 días) de Open-Meteo
para cada campo de clima/campos.json y lo guarda en <salida>/<id del campo>.json.

Se usa GitHub porque la nube de Claude comparte su dirección de internet con mucha
gente y el cupo gratis de Open-Meteo se agota temprano. Si una consulta falla,
reintenta con esperas cada vez más largas; si igual falla, deja el último pronóstico
bueno sin tocar (nunca borra ni pisa con datos vacíos).
Uso: python clima/clima_github.py clima/campos.json <carpeta_salida>"""
import datetime, json, os, sys, time, urllib.parse, urllib.request

campos_json, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
D = ("temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,"
     "weather_code,wind_gusts_10m_max,et0_fao_evapotranspiration")
C = "temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m"
ESPERAS = [60, 180, 420, 900]   # 1, 3, 7 y 15 minutos entre intentos
FRESCO_HORAS = 2                # si ya se actualizó hace menos de esto, no consulta


def ahora():
    return datetime.datetime.now(datetime.timezone.utc)


def consultar(lat, lng):
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lng, "daily": D, "current": C,
                                "timezone": "auto", "forecast_days": 7, "past_days": 92})
    for i in range(len(ESPERAS) + 1):
        try:
            r = json.load(urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?" + q, timeout=30))
            if r.get("daily") and r.get("current"):
                return r
            print("respuesta incompleta:", str(r)[:200])
        except urllib.error.HTTPError as e:
            print("intento", i + 1, "falló:", e.code, e.read()[:200].decode("utf-8", "replace"))
        except Exception as e:
            print("intento", i + 1, "falló:", e)
        if i < len(ESPERAS):
            time.sleep(ESPERAS[i])
    return None


fallas = 0
for campo in json.load(open(campos_json)):
    cid, lat, lng = campo["id"], campo["lat"], campo["lng"]
    destino = os.path.join(out, cid + ".json")
    if os.path.exists(destino) and "--forzar" not in sys.argv:
        try:
            viejo = json.load(open(destino))
            edad = ahora() - datetime.datetime.fromisoformat(viejo["actualizado"])
            if edad < datetime.timedelta(hours=FRESCO_HORAS):
                print("ya está fresco", cid, "(hace", edad, ")"); continue
        except Exception:
            pass
    r = consultar(lat, lng)
    if r is None:
        fallas += 1
        print("ERROR", cid, campo.get("nombre"), "- queda el último pronóstico bueno"); continue
    d, c = r["daily"], r["current"]
    hoy = c["time"][:10]
    dias = [{"fecha": d["time"][i], "tMax": d["temperature_2m_max"][i], "tMin": d["temperature_2m_min"][i],
             "lluviaMm": d["precipitation_sum"][i], "probLluvia": d["precipitation_probability_max"][i],
             "codigo": d["weather_code"][i], "rafagaKmh": d["wind_gusts_10m_max"][i],
             "et0Mm": d["et0_fao_evapotranspiration"][i]} for i in range(len(d["time"]))]
    res = {"campoId": cid, "lat": lat, "lng": lng, "fuente": "Open-Meteo",
           "actualizado": ahora().isoformat(timespec="seconds"),
           "zonaHoraria": r.get("timezone"), "altura": r.get("elevation"), "hoy": hoy,
           "actual": {"hora": c["time"], "temp": c["temperature_2m"], "humedad": c["relative_humidity_2m"],
                      "lluviaMm": c["precipitation"], "codigo": c["weather_code"], "vientoKmh": c["wind_speed_10m"]},
           "pronostico": [x for x in dias if x["fecha"] >= hoy], "historial": [x for x in dias if x["fecha"] < hoy]}
    tmp = destino + ".tmp"
    json.dump(res, open(tmp, "w"), ensure_ascii=False)
    os.replace(tmp, destino)
    print("OK", cid, campo.get("nombre"), len(res["pronostico"]), "días de pronóstico,", len(res["historial"]), "de historial")

print("campos con falla:", fallas)
