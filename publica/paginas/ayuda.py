"""
ayuda.py — todo lo que hace la app más fácil de entender
--------------------------------------------------------
Acá están juntos los textos de ayuda (así se cambian en un solo lugar):
  - AYUDA: para qué sirve cada pantalla y cómo usarla, paso a paso.
  - QUE_ES: qué es cada riesgo (helada, peronóspora, etc.) en palabras simples.
  - GLOSARIO: palabras del campo y de la app que pueden no conocerse.
  - explicar(): el cuadrito "💡 ¿Cómo se usa esta pantalla?" arriba de cada página.
  - mostrar(): la página "Cómo usar AgTech" (guía de primer uso).
"""

from datetime import date

import streamlit as st

import base_datos as bd

# Para cada pantalla: (para qué sirve, pasos para usarla, un consejo)
AYUDA = {
    "inicio": ("Es el resumen del día: cuántos campos tenés y si hay algo urgente.",
               ["Mirá los números de arriba (pasá el dedo o el mouse por el ⓘ para saber qué es cada uno).",
                "Si aparece algo en **Lo más urgente**, tocá esa página en el menú para ver qué hacer.",
                "Seguí la lista de **Primeros pasos** hasta tener todo en ✅."],
               "Entrá acá todas las mañanas: en 10 segundos sabés si hay que salir corriendo a algún campo."),
    "recorrida": ("Sirve para anotar cómo viste un lote cuando lo recorriste.",
                  ["Elegí el campo y el lote.",
                   "Marcá cómo estaban las plantas, el agua y si viste bichos.",
                   "Si querés, sacá fotos del lote (quedan guardadas con la recorrida).",
                   "Tocá **Guardar**."],
                  "Cuantas más recorridas cargues, mejores son las alertas: la app aprende de lo que ves."),
    "alertas": ("Avisos de cada lote: mezcla el pronóstico del clima con lo que cargaron en las recorridas.",
                ["Arriba de todo están las 🔴 urgentes.",
                 "Cada aviso dice **dónde** es, **qué pasa** y **qué hacer**.",
                 "Usá **Solo urgentes** si tenés poco tiempo."],
                "Las alertas son por lote: si un campo todavía no tiene lotes, mirá **Riesgos por campo**."),
    "riesgos": ("Te avisa si en los próximos 7 días viene helada, granizo, Zonda o clima que favorece "
                "enfermedades del olivo y la vid.",
                ["Cada campo tiene un color: 🟢 tranquilo, 🟠 atención, 🔴 urgente.",
                 "Tocá un campo para ver cada riesgo, **qué es** y **qué hacer**.",
                 "Si hay algo 🔴, avisale al encargado o al ingeniero ese mismo día."],
                "Los riesgos se calculan solos con el clima: no hace falta cargar nada."),
    "tareas": ("Es el cuaderno de trabajos del campo: qué se hizo, cuándo y cuánto costó.",
               ["Elegí el campo, el tipo de trabajo (riego, poda, fumigación…) y la fecha.",
                "Si fue en un lote solo, elegilo; si no, dejá **Todo el campo**.",
                "Escribí qué se hizo y cuánto salió (mano de obra + productos).",
                "Abajo ves el historial y cuánto se gastó en total."],
               "Anotá también los productos que aplicaste (nombre y dosis): sirve para la trazabilidad."),
    "reporte": ("Arma un PDF con el resumen del mes de un campo, para guardar o mandar por WhatsApp.",
                ["Elegí el campo, el año y el mes.",
                 "Tocá **Descargar PDF**."],
                "El PDF trae el gasto por hectárea: para eso, el campo tiene que tener cargadas sus hectáreas."),
    "en_vivo": ("Muestra un campo en este momento: el clima de ahora, el agua que necesitan las plantas "
                "y las últimas fotos del satélite.",
                ["Elegí el campo.",
                 "En **Clima ahora** ves temperatura, viento, humedad y si es buen momento para fumigar.",
                 "En **Satélite** ves la última foto sin nubes y el **verdor** de las plantas (NDVI).",
                 "Activá **Ver cómo cambió el verdor** para ver si el campo mejora o empeora."],
                "Si una parte del campo se ve más roja que el resto en el verdor, andá a mirar qué pasa ahí."),
    "medir": ("Sirve para dibujar el borde real de cada campo sobre la foto satelital. La app calcula sola "
              "las hectáreas y el perímetro, y el satélite pasa a analizar solo lo que está adentro.",
              ["Elegí el campo.",
               "Acercá el mapa hasta ver bien el alambrado.",
               "Tocá cada esquina del campo, una por una, dando la vuelta.",
               "Mirá las hectáreas y el perímetro abajo del mapa y tocá **💾 Guardar el borde**."],
              "Si te equivocás, usá **↩️ Borrar el último punto**. Para curvas, poné varios puntos seguidos."),
    "mapa": ("Muestra todos tus campos en un mapa satelital.",
             ["Acercá o alejá con los dedos o la ruedita del mouse.",
              "Tocá un punto para ver el nombre del campo."],
             "Si un campo aparece en un lugar equivocado, corregí su ubicación en **Campos y lotes**."),
    "clima": ("El clima de cada campo: ahora, los próximos 7 días y lo que llovió antes.",
              ["Elegí el campo.",
               "Arriba ves el clima de ahora, después el pronóstico y abajo la lluvia de los últimos meses.",
               "En **Historial de otros años** podés comparar con otras temporadas."],
              "1 mm de lluvia = 1 litro de agua por cada metro cuadrado de suelo."),
    "guias": ("Fichas de cada cultivo: cuándo se poda, se riega, se cosecha y qué cuidados necesita.",
              ["Elegí el cultivo y leé la ficha."],
              "Es una guía general: cada zona y cada variedad pueden cambiar un poco las fechas."),
    "sin_senal": ("Para cargar recorridas y tareas en el campo aunque no haya señal.",
                  ["Abrí esta página **desde el celular**.",
                   "Tocá el link y agregalo a la pantalla de inicio (abajo están los pasos para iPhone y Android).",
                   "En el campo cargá todo normal: se guarda en el teléfono.",
                   "Cuando vuelvas a tener señal se manda solo."],
                  "Cada persona tiene que abrir su propio link: así la app sabe quién cargó cada cosa."),
    "diagnostico": ("Le mandás fotos de una planta a una inteligencia artificial y te dice qué puede tener.",
                    ["Sacá una foto de cerca y otra de la planta entera.",
                     "Elegí el lote y subí las fotos.",
                     "Leé el resultado y, si es algo serio, consultalo con el ingeniero."],
                    "Fotos con buena luz y bien enfocadas dan mejores respuestas."),
    "campos": ("Acá se crean y se corrigen los campos y, adentro de cada campo, sus lotes.",
               ["Para un campo nuevo: tocá en el mapa dónde está, poné nombre y hectáreas y guardá.",
                "Para dividirlo: abrí el campo y usá **➕ Agregar lote** (nombre, cultivo y hectáreas).",
                "Para corregir algo, abrí el campo y cambiá los datos."],
               "Un **lote** es una parte del campo con un solo cultivo (por ejemplo «Olivos del fondo»)."),
    "permisos": ("Sumás a tus empleados para que carguen datos en TU cuenta, y decidís qué puede hacer cada uno.",
                 ["Creá a la persona con su nombre y un PIN.",
                  "Marcá si puede cargar datos y qué campos puede ver.",
                  "Pasale el link de la app, el email de tu cuenta, su nombre y su PIN.",
                  "Él entra desde la pestaña **👷 Soy empleado**."],
                 "Si alguien deja de trabajar con vos, quitale el acceso desde acá."),
    "cuenta": ("Ves los datos de tu cuenta y podés cambiar la contraseña.",
               ["Escribí la contraseña actual.",
                "Escribí dos veces la nueva y tocá **Cambiar contraseña**."],
               "Si te olvidás la contraseña no hay forma de recuperarla: anotala en un lugar seguro."),
}

# Qué es cada riesgo, explicado sin palabras técnicas
QUE_ES = {
    "helada": "La temperatura baja de 0 °C y el agua dentro de brotes y flores se congela y los quema.",
    "granizo": "Piedras de hielo que rompen hojas y frutos. Las heridas después dejan entrar enfermedades.",
    "viento": "Viento muy fuerte. El Zonda además es caliente y seco: deshidrata las plantas en pocas horas.",
    "peronospora": "Hongo de la vid que aparece después de lluvias con calor. Deja manchas como de aceite "
                   "en las hojas y puede secar los racimos.",
    "oidio": "Hongo de la vid que aparece con días templados (aunque no llueva). Deja un polvillo blanco "
             "como ceniza en hojas y uvas.",
    "botrytis": "Podredumbre gris de los racimos. Aparece con humedad y lluvia cuando la uva está madurando.",
    "repilo": "Hongo del olivo que aparece con lluvias y frío moderado. Hace manchas redondas en las hojas "
              "y las hojas se caen.",
    "lepra": "Hongo del olivo que pudre las aceitunas cuando llueve con calor, cerca de la cosecha.",
    "tuberculosis": "Bacteria del olivo que entra por las heridas (de helada, granizo o poda) y hace "
                    "bultos en ramas.",
}

GLOSARIO = {
    "Campo": "Una finca o propiedad. Puede tener uno o varios lotes.",
    "Lote": "Una parte del campo con un solo cultivo y un manejo parecido.",
    "Hectárea (ha)": "10.000 m², más o menos una manzana de ciudad o una cancha y media de fútbol.",
    "Perímetro": "El largo total del borde del campo (sirve para calcular alambrado o cortinas de árboles).",
    "Recorrida":"Cuando alguien camina el lote y anota cómo lo vio.",
    "mm de lluvia": "1 mm = 1 litro de agua por metro cuadrado. 10 mm es una lluvia moderada.",
    "Ráfaga": "El golpe de viento más fuerte. Más de 60 km/h ya puede romper cosas.",
    "Humedad (%)": "Cuánta agua hay en el aire. Muy alta favorece hongos; muy baja (Zonda) seca las plantas.",
    "Helada": "Cuando la temperatura baja de 0 °C.",
    "Preventivo": "Producto que se aplica ANTES de que aparezca la enfermedad, para que no entre.",
    "Cobre / cúprico": "Producto preventivo muy usado contra hongos y bacterias, sobre todo en olivo.",
    "Azufre": "Producto clásico contra el oídio de la vid.",
    "Severidad": "Qué tan grave es un aviso: 🔴 Urgente (hoy), 🟠 Atención (esta semana), 🔵 Aviso (para saber).",
    "NDVI (verdor)": "Número de 0 a 1 que calcula el satélite: cuanto más alto, más hojas verdes y activas.",
    "Sentinel-2": "Satélite europeo gratuito que saca fotos de todos los campos cada 2 a 5 días.",
    "ET0 (evapotranspiración)": "Los mm de agua que el suelo y las plantas pierden por día por el sol, "
                                "el calor y el viento. Sirve para calcular cuánto regar.",
    "Balance de agua": "Lluvia menos lo que se perdió (ET0). Si es negativo, el riego tiene que cubrir la diferencia.",
    "PIN": "Tu clave de números para entrar. No se la pases a nadie.",
}


def aprendiendo():
    """True si la persona dejó prendidas las ayudas (botón del menú de la izquierda)."""
    return st.session_state.get("modo_aprender", True)


def explicar(pagina):
    """Pone arriba de la página un cuadro desplegable con la explicación."""
    if not aprendiendo() or pagina not in AYUDA:
        return
    para_que, pasos, consejo = AYUDA[pagina]
    with st.expander("💡 ¿Para qué sirve esta pantalla y cómo se usa?"):
        st.markdown(f"**Para qué sirve:** {para_que}")
        st.markdown("\n".join(f"{i}. {p}" for i, p in enumerate(pasos, 1)))
        st.markdown(f"👉 **Consejo:** {consejo}")


def leyenda_colores():
    st.caption("Colores: 🔴 Urgente, actuar hoy · 🟠 Atención, esta semana · 🔵 Aviso, para tener en cuenta · "
               "🟢 Todo bien")


def primeros_pasos(usuario):
    """Lista de cosas para dejar la app lista, con ✅ en las que ya están hechas."""
    campos = bd.listar_campos(usuario)
    hay_lotes = any(bd.listar_lotes(c["id"]) for c in campos)
    hay_tareas = any(bd.listar_tareas(c["id"]) for c in campos)
    hay_recorridas = any(bd.recorridas_del_campo(c["id"], "2000-01-01", date.today().isoformat())
                         for c in campos)
    pasos = [
        (bool(campos), "Tener tus campos cargados", "Campos y lotes"),
        (bool(campos) and all(c["borde"] for c in campos), "Dibujar el borde de cada campo (mide las hectáreas)",
         "Medir campos"),
        (hay_lotes, "Dividir los campos en lotes (qué cultivo hay en cada parte)", "Campos y lotes"),
        (hay_recorridas, "Cargar tu primera recorrida", "Cargar recorrida"),
        (hay_tareas, "Anotar tu primera tarea con su costo", "Tareas y costos"),
    ]
    hechos = sum(p[0] for p in pasos)
    if hechos == len(pasos):
        return
    st.subheader("🚀 Primeros pasos")
    st.progress(hechos / len(pasos), text=f"{hechos} de {len(pasos)} listos")
    for hecho, texto, pagina in pasos:
        st.markdown(f"{'✅' if hecho else '⬜'} {texto}" + ("" if hecho else f" → menú **{pagina}**"))


def mostrar():
    """Página: Cómo usar AgTech (guía de primer uso)."""
    st.title("🎓 Cómo usar AgTech")
    st.write("AgTech es el cuaderno de campo en el celular: te avisa cuándo viene un problema "
             "(clima o enfermedades), anotás lo que se ve y lo que se hace, y al final de mes tenés el resumen.")

    st.subheader("Un día normal con la app")
    st.markdown(
        "1. ☀️ **A la mañana**, abrí **Inicio**: si hay algo 🔴 urgente, aparece ahí.\n"
        "2. ⚠️ Mirá **Riesgos por campo** para ver si viene helada, granizo, Zonda o clima de hongos.\n"
        "   Antes de fumigar o regar, fijate en **Campo en vivo** el viento de ahora y el agua que falta.\n"
        "3. 🚜 **En el campo**, cargá una **recorrida** (cómo viste el lote) y las **tareas** que se hicieron.\n"
        "4. 📄 **A fin de mes**, bajá el **Reporte mensual** en PDF.")

    st.subheader("¿Qué significan los colores?")
    c1, c2, c3, c4 = st.columns(4)
    c1.error("🔴 **Urgente**  \nHay que actuar hoy.")
    c2.warning("🟠 **Atención**  \nOrganizalo esta semana.")
    c3.info("🔵 **Aviso**  \nPara tener en cuenta.")
    c4.success("🟢 **Todo bien**  \nNada que hacer.")

    st.subheader("Cada pantalla del menú")
    nombres = {"inicio": "🏠 Inicio", "recorrida": "📝 Cargar recorrida", "alertas": "🚨 Alertas",
               "riesgos": "⚠️ Riesgos por campo", "en_vivo": "📡 Campo en vivo", "tareas": "🧰 Tareas y costos",
               "reporte": "📄 Reporte mensual", "mapa": "🗺️ Mapa", "clima": "⛅ Clima",
               "guias": "📖 Guías de cultivo", "campos": "🌾 Campos y lotes", "medir": "📐 Medir campos",
               "permisos": "👷 Mis empleados", "cuenta": "🔑 Mi cuenta"}
    for clave, nombre in nombres.items():
        para_que, pasos, consejo = AYUDA[clave]
        with st.expander(f"{nombre} — {para_que}"):
            st.markdown("\n".join(f"{i}. {p}" for i, p in enumerate(pasos, 1)))
            st.markdown(f"👉 **Consejo:** {consejo}")

    st.subheader("Los riesgos, explicados")
    import clima  # acá adentro para no hacer lenta la carga de la app
    for clave, que_es in QUE_ES.items():
        emoji, titulo, que_hacer = clima.RIESGOS[clave]
        with st.expander(f"{emoji} {titulo}"):
            st.markdown(f"**Qué es:** {que_es}  \n**Qué hacer cuando aparece:** {que_hacer}")

    st.subheader("📚 Palabras que vas a ver")
    buscar = st.text_input("Buscar una palabra", placeholder="Ej: ráfaga")
    for palabra, significado in GLOSARIO.items():
        if buscar.lower() in (palabra + significado).lower():
            st.markdown(f"**{palabra}:** {significado}")

    st.info("Las ayudas 💡 de cada pantalla se pueden apagar en el menú de la izquierda, "
            "con el botón **Mostrar ayudas**.")
