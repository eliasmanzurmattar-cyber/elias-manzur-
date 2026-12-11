"""
app.py  —  PUNTO DE ENTRADA DE LA APP
-------------------------------------
Para abrir la app, en la terminal escribí:

    py -m streamlit run app.py

(o hacé doble clic en iniciar.bat)

Este archivo:
  1. crea la base de datos si no existe,
  2. pide entrar con nombre y PIN,
  3. arma el menú de la izquierda según los permisos de cada persona.
"""

import importlib
import os
import sys
import time

# El servidor de Streamlit está en hora de Londres (UTC): sin esto, después de las 21 hs
# la app creía que ya era "mañana" (fechas de recorridas y tareas, pronóstico de "hoy").
os.environ["TZ"] = "America/Argentina/Buenos_Aires"
time.tzset()

import streamlit as st


# Cuando se sube código nuevo a GitHub, Streamlit vuelve a leer app.py, pero a veces
# sigue usando la versión VIEJA de los otros archivos (clima.py, satelite.py, etc.).
# Esto se fija qué archivos cambiaron y los vuelve a cargar.
@st.cache_resource
def _fechas_de_archivos():
    return {}  # nombre del módulo -> fecha de modificación (se guarda mientras el servidor esté prendido)


def _recargar_si_cambiaron():
    fechas = _fechas_de_archivos()
    nombres = [n for n in list(sys.modules) if n in ("base_datos", "cultivos", "clima", "satelite")
               or n.startswith("paginas.")]
    nombres.sort(key=lambda n: n.startswith("paginas."))  # primero los de base, después las páginas
    cambio_algo = False
    for nombre in nombres:
        archivo = getattr(sys.modules[nombre], "__file__", None)
        if not archivo or not os.path.exists(archivo):
            continue
        fecha = os.path.getmtime(archivo)
        # Si cambió este archivo (o uno anterior), lo recargamos; las páginas se recargan
        # todas juntas para que ninguna se quede con pedazos viejos de otra.
        if (nombre in fechas and fechas[nombre] != fecha) or (cambio_algo and nombre.startswith("paginas.")):
            importlib.reload(sys.modules[nombre])
            cambio_algo = True
        fechas[nombre] = fecha


_recargar_si_cambiaron()

import base_datos as bd  # noqa: E402
from paginas import (alertas, ayuda, campos, clima_pagina, cuenta, en_vivo, guias, inicio, medir,
                     mapa, permisos, recorrida, reporte, riesgos, tareas)

st.set_page_config(page_title="AgTech", page_icon="🌱", layout="wide")


def entrar(cuenta_id, usuario_id):
    st.session_state["cuenta_id"] = cuenta_id
    st.session_state["usuario_id"] = usuario_id
    st.rerun()


def pantalla_entrar():
    st.title("🌱 AgTech")
    st.write("El cuaderno de campo en el celular: clima, riesgos, recorridas, tareas y costos de tus campos. "
             "**Gratis.** Cada cuenta es privada: nadie más ve tus datos.")
    t_entrar, t_crear, t_empleado = st.tabs(["🔑 Entrar", "✨ Crear cuenta nueva", "👷 Soy empleado"])

    with t_entrar:
        with st.form("entrar"):
            email = st.text_input("Email")
            clave = st.text_input("Contraseña", type="password")
            if st.form_submit_button("Entrar", type="primary"):
                cuenta_id, resultado = bd.entrar_dueno(email, clave)
                if cuenta_id:
                    entrar(cuenta_id, resultado)
                st.error(resultado)

    with t_crear:
        st.caption("Creá tu cuenta en 1 minuto. Después cargás tus campos y, si querés, sumás a tus empleados.")
        with st.form("crear"):
            nombre = st.text_input("Tu nombre")
            email = st.text_input("Tu email")
            clave = st.text_input("Elegí una contraseña (mínimo 8 letras o números)", type="password")
            clave2 = st.text_input("Repetí la contraseña", type="password")
            if st.form_submit_button("Crear mi cuenta", type="primary"):
                if clave != clave2:
                    st.error("Las dos contraseñas no son iguales.")
                else:
                    cuenta_id, resultado = bd.crear_cuenta(email, nombre, clave)
                    if cuenta_id:
                        entrar(cuenta_id, resultado)
                    st.error(resultado)
        st.caption("🔒 Tu contraseña se guarda cifrada. Anotala en un lugar seguro.")

    with t_empleado:
        st.caption("Si trabajás para alguien que usa AgTech, entrá con **el email de su cuenta**, "
                   "tu nombre y el PIN que te dio.")
        with st.form("empleado"):
            email = st.text_input("Email de la cuenta de tu patrón")
            nombre = st.text_input("Tu nombre")
            pin = st.text_input("Tu PIN", type="password")
            if st.form_submit_button("Entrar", type="primary"):
                cuenta_id, resultado = bd.entrar_empleado(email, nombre, pin)
                if cuenta_id:
                    entrar(cuenta_id, resultado)
                st.error(resultado)


# ---------------------------- inicio de la app ----------------------------
if not bd.url_nube():
    st.error("Falta configurar la base de datos de la app.")
    st.stop()

usuario = bd.traer_usuario(st.session_state.get("usuario_id")) if st.session_state.get("cuenta_id") else None
if usuario is None:
    st.session_state.pop("cuenta_id", None)
    pantalla_entrar()
    st.stop()

# Guardamos el usuario para que lo usen las páginas.
st.session_state["usuario"] = usuario
with st.sidebar:
    st.write(f"👤 **{usuario['nombre']}**" + (" (dueño)" if usuario["es_dueno"] else ""))
    st.caption("🔒 Cuenta privada: solo vos y tus empleados ven estos datos.")
    # Interruptor para mostrar u ocultar los cuadros "💡 ¿Para qué sirve esta pantalla?"
    st.toggle("💡 Mostrar ayudas", value=True, key="modo_aprender")
    if st.button("Salir"):
        st.session_state.clear()
        st.rerun()

# Armamos el menú, separado en grupos. Cada página es una función mostrar() de la carpeta paginas/.
dia_a_dia = [st.Page(inicio.mostrar, title="Inicio", icon="🏠", url_path="inicio", default=True)]
if usuario["puede_cargar"]:
    dia_a_dia.append(st.Page(recorrida.mostrar, title="Cargar recorrida", icon="📝", url_path="recorrida"))
dia_a_dia += [
    st.Page(tareas.mostrar, title="Tareas y costos", icon="🧰", url_path="tareas"),
]
mirar = [
    st.Page(en_vivo.mostrar, title="Campo en vivo", icon="📡", url_path="en-vivo"),
    st.Page(riesgos.mostrar, title="Riesgos por campo", icon="⚠️", url_path="riesgos"),
    st.Page(alertas.mostrar, title="Alertas de lotes", icon="🚨", url_path="alertas"),
    st.Page(clima_pagina.mostrar, title="Clima y pronóstico", icon="⛅", url_path="clima"),
    st.Page(mapa.mostrar, title="Mapa", icon="🗺️", url_path="mapa"),
]
administrar = [
    st.Page(reporte.mostrar, title="Reporte mensual", icon="📄", url_path="reporte"),
    st.Page(campos.mostrar, title="Campos y lotes", icon="🌾", url_path="campos"),
    st.Page(medir.mostrar, title="Medir campos", icon="📐", url_path="medir"),
]
if usuario["es_dueno"]:
    administrar.append(st.Page(permisos.mostrar, title="Mis empleados", icon="👷", url_path="permisos"))
    administrar.append(st.Page(cuenta.mostrar, title="Mi cuenta", icon="🔑", url_path="cuenta"))
aprender = [
    st.Page(ayuda.mostrar, title="Cómo usar AgTech", icon="🎓", url_path="como-usar"),
    st.Page(guias.mostrar, title="Guías de cultivo", icon="📖", url_path="guias"),
]

st.navigation({"📅 Día a día": dia_a_dia, "👀 Ver los campos": mirar,
               "🗂️ Administrar": administrar, "🎓 Aprender": aprender}, expanded=True).run()
