"""
cultivos.py
-----------
Datos de cada cultivo: cuándo hay riesgo de helada, cuánto calor aguanta,
qué hongos y plagas lo atacan, y guías simples. También dice qué hacer
ante cada alerta. Si querés agregar un cultivo, copiá un bloque y cambiá
los números.

Los meses están pensados para el hemisferio SUR (Argentina). Si el campo
está en el hemisferio norte, clima.py los corre 6 meses solo.
"""

# Cada cultivo tiene:
#   nombre        -> cómo se muestra
#   seco30        -> si en 30 días llueve menos que esto (mm), puede faltar agua
#   calor         -> temperatura máxima (°C) que empieza a hacer daño
#   helada_meses  -> meses en que una helada hace mucho daño (brotación, flor)
#   helada_t      -> temperatura (°C) a la que ya hay daño en esos meses
#   hongo         -> nombre, temperaturas que le gustan y lluvia (mm/semana)
#   plagas        -> bichos a vigilar
#   etapas        -> qué pasa con la planta cada mes (1=enero ... 12=diciembre)
PERFILES = {
    "olivo": {
        "nombre": "Olivo", "seco30": 30, "calor": 40,
        "helada_meses": [9, 10, 11, 4, 5], "helada_t": -2,
        "hongo": {"nombre": "repilo (manchas en hojas)", "t_min": 8, "t_max": 22, "lluvia": 8},
        "plagas": ["cochinilla negra o escamas", "margaronia (polilla del olivo)", "ácaros"],
        "etapas": {1: "Crecimiento del fruto y endurecimiento del carozo", 2: "Crecimiento del fruto",
                   3: "Envero: la aceituna cambia de color", 4: "Maduración y comienzo de cosecha",
                   5: "Cosecha", 6: "Cosecha y reposo", 7: "Reposo de invierno", 8: "Poda y fin del reposo",
                   9: "Brotación", 10: "Floración", 11: "Floración y cuaje", 12: "Cuaje y crecimiento del fruto"},
    },
    "vid": {
        "nombre": "Vid (viñedo)", "seco30": 30, "calor": 38,
        "helada_meses": [9, 10, 11], "helada_t": -1,
        "hongo": {"nombre": "peronóspora y botrytis (podredumbre)", "t_min": 10, "t_max": 28, "lluvia": 10},
        "plagas": ["polilla de la vid (Lobesia)", "cochinilla harinosa", "trips", "hormigas"],
        "etapas": {1: "Envero: la uva cambia de color", 2: "Maduración y comienzo de vendimia", 3: "Vendimia",
                   4: "Fin de vendimia", 5: "Caída de hojas", 6: "Reposo", 7: "Reposo y poda",
                   8: "Poda y lloro", 9: "Brotación", 10: "Crecimiento de brotes", 11: "Floración",
                   12: "Cuaje y crecimiento de los granos"},
    },
    "pepita": {
        "nombre": "Manzano o peral", "seco30": 35, "calor": 37,
        "helada_meses": [9, 10], "helada_t": -2,
        "hongo": {"nombre": "sarna (manchas oscuras)", "t_min": 8, "t_max": 24, "lluvia": 5},
        "plagas": ["carpocapsa (gusano de la pera y la manzana)", "pulgones", "arañuela roja"],
        "etapas": {1: "Crecimiento del fruto", 2: "Cosecha temprana", 3: "Cosecha", 4: "Fin de cosecha",
                   5: "Caída de hojas", 6: "Reposo", 7: "Reposo y poda", 8: "Hinchazón de yemas",
                   9: "Floración", 10: "Cuaje", 11: "Raleo y crecimiento del fruto", 12: "Crecimiento del fruto"},
    },
    "carozo": {
        "nombre": "Durazno, ciruelo o cerezo", "seco30": 35, "calor": 38,
        "helada_meses": [8, 9, 10], "helada_t": -2,
        "hongo": {"nombre": "torque y monilia", "t_min": 10, "t_max": 25, "lluvia": 5},
        "plagas": ["grafolita (polilla del duraznero)", "mosca de los frutos", "pulgones"],
        "etapas": None,
    },
    "citricos": {
        "nombre": "Cítricos", "seco30": 50, "calor": 40,
        "helada_meses": [6, 7, 8], "helada_t": -2,
        "hongo": {"nombre": "sarna y mancha negra", "t_min": 15, "t_max": 30, "lluvia": 10},
        "plagas": ["cochinillas", "minador de la hoja", "psílido (transmite HLB)", "mosca de los frutos"],
        "etapas": None,
    },
    "nogal": {
        "nombre": "Nogal", "seco30": 40, "calor": 38,
        "helada_meses": [9, 10], "helada_t": -1,
        "hongo": {"nombre": "bacteriosis (manchas negras)", "t_min": 10, "t_max": 25, "lluvia": 5},
        "plagas": ["carpocapsa", "pulgones"],
        "etapas": None,
    },
    "almendro": {
        "nombre": "Almendro", "seco30": 35, "calor": 38,
        "helada_meses": [7, 8, 9], "helada_t": -2,
        "hongo": {"nombre": "monilia y mancha ocre", "t_min": 10, "t_max": 25, "lluvia": 5},
        "plagas": ["pulgones", "ácaros", "polilla del duraznero"],
        "etapas": None,
    },
    "finas": {
        "nombre": "Arándano, frutilla o frutas finas", "seco30": 45, "calor": 35,
        "helada_meses": [9, 10], "helada_t": -1,
        "hongo": {"nombre": "botrytis (moho gris)", "t_min": 12, "t_max": 28, "lluvia": 5},
        "plagas": ["trips", "mosca de alas manchadas", "pulgones"],
        "etapas": None,
    },
    "granos": {
        "nombre": "Granos (maíz, soja, trigo, girasol)", "seco30": 40, "calor": 35,
        "helada_meses": [9, 10, 11, 3, 4, 5], "helada_t": -1,
        "hongo": {"nombre": "roya y manchas en hojas", "t_min": 15, "t_max": 28, "lluvia": 15},
        "plagas": ["chinches", "isocas (orugas)", "pulgones", "trips"],
        "etapas": None,
    },
    "hortalizas": {
        "nombre": "Hortalizas", "seco30": 40, "calor": 33,
        "helada_meses": list(range(1, 13)), "helada_t": 0,
        "hongo": {"nombre": "tizón y mildiu", "t_min": 10, "t_max": 25, "lluvia": 5},
        "plagas": ["pulgones", "mosca blanca", "trips", "polilla del tomate"],
        "etapas": None,
    },
    "pasturas": {
        "nombre": "Pasturas o forrajes", "seco30": 35, "calor": 36,
        "helada_meses": [10, 11, 3], "helada_t": -2,
        "hongo": {"nombre": "roya", "t_min": 15, "t_max": 28, "lluvia": 15},
        "plagas": ["isocas", "pulgones", "tucuras"],
        "etapas": None,
    },
    "otro": {
        "nombre": "Otro cultivo", "seco30": 35, "calor": 37,
        "helada_meses": [8, 9, 10, 11], "helada_t": -1,
        "hongo": {"nombre": "hongos", "t_min": 10, "t_max": 28, "lluvia": 10},
        "plagas": ["pulgones", "cochinillas", "orugas"],
        "etapas": None,
    },
}

# Guías simples: qué necesita cada cultivo y qué problemas buscar.
GUIAS = {
    "olivo": {
        "necesita": "Mucho sol, suelo que drene bien y riego regular en primavera y verano. Aguanta la sequía, "
                    "pero si le falta agua en floración y cuaje da menos aceitunas.",
        "problemas": [("Cochinilla o escamas", "Bultitos marrones o blancos en ramitas y hojas pegajosas o con hollín negro."),
                      ("Repilo", "Manchas redondas grises o marrones en las hojas, que después se caen."),
                      ("Margaronia", "Brotes nuevos comidos y con telitas. Es una oruga verde."),
                      ("Falta de agua", "Hojas que se enrulan hacia adentro y aceitunas arrugadas.")],
    },
    "vid": {
        "necesita": "Sol pleno, inviernos fríos y poca humedad. Un poco de estrés de agua después del envero "
                    "mejora la calidad de la uva.",
        "problemas": [("Peronóspora", "Manchas amarillas como de aceite arriba de la hoja y polvillo blanco abajo."),
                      ("Oídio", "Polvillo blanco o ceniza sobre hojas y racimos."),
                      ("Botrytis", "Granos podridos con moho gris, sobre todo si llueve cerca de cosecha."),
                      ("Polilla de la vid", "Granos comidos o con telitas y larvas en los racimos."),
                      ("Granizo", "Hojas rotas y granos partidos. Las heridas facilitan hongos.")],
    },
    "pepita": {
        "necesita": "Frío en invierno, riego frecuente en verano y control sanitario desde la floración.",
        "problemas": [("Carpocapsa", "Frutos con un agujerito y aserrín marrón: hay un gusano adentro."),
                      ("Sarna", "Manchas oscuras y ásperas en hojas y frutos después de lluvias."),
                      ("Arañuela", "Hojas con puntitos amarillos y aspecto bronceado."),
                      ("Helada en flor", "Flores con el centro negro después de una noche muy fría.")],
    },
    "carozo": {
        "necesita": "Frío en invierno, protección contra heladas en floración y buen drenaje.",
        "problemas": [("Torque", "Hojas nuevas abolladas y rojizas en primavera."),
                      ("Monilia", "Flores y frutos podridos con moho color ceniza."),
                      ("Grafolita", "Brotes que se secan desde la punta y frutos con galerías.")],
    },
    "citricos": {
        "necesita": "Clima sin heladas fuertes, riego frecuente y suelo con buen drenaje.",
        "problemas": [("Cochinillas", "Escamitas pegadas a hojas y frutos, con hollín negro."),
                      ("Minador", "Hojas nuevas con caminitos plateados y enruladas."),
                      ("Psílido (HLB)", "Enfermedad muy grave: avisá enseguida al SENASA o a un técnico.")],
    },
    "nogal": {
        "necesita": "Suelo profundo, mucho riego en verano y cuidado con heladas tardías.",
        "problemas": [("Bacteriosis", "Manchas negras en hojas y nueces después de lluvias."),
                      ("Carpocapsa", "Nueces con agujero que se caen antes de tiempo.")],
    },
    "almendro": {
        "necesita": "Inviernos suaves, buen drenaje y cuidado con heladas porque florece temprano.",
        "problemas": [("Helada en flor", "Flores negras y poca cuaja."),
                      ("Monilia", "Flores y ramitas que se secan de golpe.")],
    },
    "finas": {
        "necesita": "Suelo suelto (ácido para arándano), goteo frecuente y protección de heladas en flor.",
        "problemas": [("Botrytis", "Frutos con moho gris, sobre todo con humedad."),
                      ("Mosca de alas manchadas", "Frutos blandos con larvitas adentro.")],
    },
    "granos": {
        "necesita": "Lluvia suficiente en floración y llenado de grano, siembra en fecha y control de malezas.",
        "problemas": [("Sequía", "Hojas enruladas al mediodía y plantas más bajas."),
                      ("Chinches", "Granos chuzos o vacíos en soja."),
                      ("Roya", "Pústulas color óxido en las hojas.")],
    },
    "hortalizas": {
        "necesita": "Riego frecuente, suelo con materia orgánica y protección contra heladas.",
        "problemas": [("Pulgones y mosca blanca", "Insectitos debajo de las hojas, hojas pegajosas."),
                      ("Tizón", "Manchas marrones con anillos en las hojas.")],
    },
    "pasturas": {
        "necesita": "Lluvia o riego regular, no pastorear al ras y fertilizar.",
        "problemas": [("Isocas", "Hojas comidas en manchones."), ("Tucuras", "Saltamontes en cantidad.")],
    },
    "otro": {
        "necesita": "Cargá recorridas seguido y pedí el diagnóstico con IA para conocer mejor tu cultivo.",
        "problemas": [],
    },
}

RIEGOS = {"goteo": "Goteo", "aspersion": "Aspersión", "surco": "Surco o manto", "secano": "Sin riego (secano)"}

# Lo que podés marcar en una recorrida.
SINTOMAS = {
    "amarillas": "Hojas amarillas", "marchitas": "Hojas secas o caídas", "manchas": "Manchas en hojas o frutos",
    "bichos": "Bichos o insectos", "frutos": "Frutos dañados o caídos", "ramas": "Ramas secas",
    "maleza": "Mucha maleza", "charcos": "Charcos o agua estancada", "granizo": "Daño por granizo o viento",
}

ESTADOS = {1: "😟 Muy mal", 2: "🙁 Mal", 3: "😐 Regular", 4: "🙂 Bien", 5: "😄 Muy bien"}

# Cada tipo de alerta: título, ícono y QUÉ HACER.
ALERTAS = {
    "agua_falta": ("Le falta agua", "🏜️",
                   "Revisá que el riego funcione (goteros tapados, bomba, turno de agua). Regá temprano a la mañana "
                   "o a la tarde. Si es secano, priorizá los lotes en floración o llenado de fruto."),
    "agua_exceso": ("Exceso de lluvia", "🌧️",
                    "Abrí desagües y evitá entrar con máquinas al lote mojado. Suspendé el riego. Después de la lluvia "
                    "revisá hongos y raíces en las zonas bajas."),
    "helada": ("Riesgo de helada", "❄️",
               "Regá el día anterior (el suelo húmedo guarda calor), mantené el suelo limpio de pasto y, si tenés, "
               "prepará quemadores o aspersión antihelada. Al otro día revisá flores y brotes."),
    "calor": ("Calor extremo", "🌡️",
              "Regá antes del calor, no podes ni apliques productos en las horas de más sol. Vigilá golpe de sol "
              "en frutos y estrés en plantas jóvenes."),
    "hongos": ("Clima favorable para hongos", "🍄",
               "Recorré el lote buscando manchas. Si se viene lluvia, consultá a tu técnico por una aplicación "
               "preventiva. Mejorá la aireación (poda en verde, deshoje)."),
    "plaga": ("Bichos o plagas", "🐛",
              "Mirá debajo de las hojas y en frutos, contá cuántas plantas tienen bichos y sacá una foto. Si son "
              "muchas, consultá a tu técnico antes de aplicar. Usá trampas para monitorear."),
    "plantas": ("Plantas con síntomas", "🍂",
                "Sacá fotos de cerca y pedí el diagnóstico con IA. Fijate si el problema está en una zona o en "
                "todo el lote (si es una zona suele ser agua, suelo o riego)."),
    "granizo": ("Granizo o viento fuerte", "🌩️",
                "Si tenés malla antigranizo, verificá que esté cerrada. Después de la tormenta recorré el lote, "
                "sacá fotos para el seguro y consultá por un tratamiento para que las heridas no se infecten."),
    "sin_datos": ("Sin controlar", "⏰",
                  "Hace mucho que nadie carga una recorrida de este lote. Andá a verlo y cargá cómo está."),
}

SEVERIDAD = {"alta": "🔴 Urgente", "media": "🟠 Atención", "info": "🔵 Aviso"}


def nombre_cultivo(clave):
    return PERFILES.get(clave, PERFILES["otro"])["nombre"]
