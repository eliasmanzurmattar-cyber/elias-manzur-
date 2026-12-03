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

import streamlit as st


# Cuando se sube código nuevo a GitHub, Streamlit vuelve a leer app.py, pero a veces
# sigue usando la versión VIEJA de los otros archivos (clima.py, satelite.py, etc.).
# Esto se fija qué archivos cambiaron y los vuelve a cargar.
@st.cache_resource
def _fechas_de_archivos():
    return {}  # nombre del módulo -> fecha de modificación (se guarda mientras el servidor esté prendido)


def _recargar_si_cambiaron():
    fechas = _fechas_de_archivos()
    nombres = [n for n in list(sys.modules) if n in ("base_datos", "cultivos", "clima", "satelite", "ia")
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
from paginas import (alertas, ayuda, campos, clima_pagina, diagnostico, en_vivo, guias, inicio, medir,
                     mapa, permisos, recorrida, reporte, riesgos, sin_senal, tareas)

st.set_page_config(page_title="AgTech", page_icon="🌱", layout="wide")
bd.crear_tablas()


def pantalla_primer_uso():
    """La primera vez no hay nadie: creamos al dueño."""
    st.title("🌱 Bienvenido a AgTech")
    st.write("Es la primera vez que abrís la app. Creá tu usuario de **dueño**: "
             "vas a ser la única persona que decide qué puede hacer cada uno.")
    with st.form("primer_uso"):
        nombre = st.text_input("Tu nombre")
        pin = st.text_input("Elegí un PIN (4 a 8 números)", type="password")
        if st.form_submit_button("Crear y entrar", type="primary"):
            if not nombre.strip() or not pin.isdigit() or not 4 <= len(pin) <= 8:
                st.error("Poné un nombre y un PIN de 4 a 8 números.")
            else:
                bd.crear_usuario(nombre, pin, es_dueno=True)
                usuario, _ = bd.verificar_pin(nombre, pin)
                st.session_state["usuario_id"] = usuario["id"]
                st.rerun()


def pantalla_entrar():
    st.title("🌱 AgTech")
    st.write("El cuaderno de campo en el celular: clima, riesgos, recorridas, tareas y costos de cada campo.")
    with st.form("entrar"):
        # Se escribe el nombre (no se muestra la lista, así desde internet
        # nadie ve quiénes trabajan con vos).
        nombre = st.text_input("Tu nombre")
        pin = st.text_input("PIN", type="password")
        if st.form_submit_button("Entrar", type="primary"):
            usuario, mensaje = bd.verificar_pin(nombre, pin)
            if usuario:
                st.session_state["usuario_id"] = usuario["id"]
                st.rerun()
            else:
                st.error(mensaje)
    st.caption("¿No tenés usuario o te olvidaste el PIN? Pedíselo al dueño de la app.")


# ---------------------------- inicio de la app ----------------------------
if not bd.hay_usuarios():
    pantalla_primer_uso()
    st.stop()

usuario = bd.traer_usuario(st.session_state.get("usuario_id"))
if usuario is None:
    pantalla_entrar()
    st.stop()

# Guardamos el usuario para que lo usen las páginas.
st.session_state["usuario"] = usuario

# Si alguien cargó cosas SIN SEÑAL y ya se subieron, las pasamos a la base.
# (lo revisamos como mucho una vez por minuto, para no hacer lenta la app)
import time  # noqa: E402

if time.time() - st.session_state.get("revisado_pendientes", 0) > 60:
    st.session_state["revisado_pendientes"] = time.time()
    try:
        nuevas = bd.procesar_pendientes()
        if nuevas:
            st.toast(f"📲 Llegaron {nuevas} carga(s) hechas sin señal.")
    except Exception:
        pass

with st.sidebar:
    st.write(f"👤 **{usuario['nombre']}**" + (" (dueño)" if usuario["es_dueno"] else ""))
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
    st.Page(sin_senal.mostrar, title="Usar sin señal", icon="📲", url_path="sin-senal"),
]
mirar = [
    st.Page(en_vivo.mostrar, title="Campo en vivo", icon="📡", url_path="en-vivo"),
    st.Page(riesgos.mostrar, title="Riesgos por campo", icon="⚠️", url_path="riesgos"),
    st.Page(alertas.mostrar, title="Alertas de lotes", icon="🚨", url_path="alertas"),
    st.Page(clima_pagina.mostrar, title="Clima y pronóstico", icon="⛅", url_path="clima"),
    st.Page(mapa.mostrar, title="Mapa", icon="🗺️", url_path="mapa"),
]
if usuario["puede_usar_ia"]:
    mirar.append(st.Page(diagnostico.mostrar, title="Diagnóstico con IA", icon="🤖", url_path="diagnostico"))
administrar = [
    st.Page(reporte.mostrar, title="Reporte mensual", icon="📄", url_path="reporte"),
    st.Page(campos.mostrar, title="Campos y lotes", icon="🌾", url_path="campos"),
    st.Page(medir.mostrar, title="Medir campos", icon="📐", url_path="medir"),
]
if usuario["es_dueno"]:
    administrar.append(st.Page(permisos.mostrar, title="Personas y permisos", icon="🔑", url_path="permisos"))
aprender = [
    st.Page(ayuda.mostrar, title="Cómo usar AgTech", icon="🎓", url_path="como-usar"),
    st.Page(guias.mostrar, title="Guías de cultivo", icon="📖", url_path="guias"),
]

st.navigation({"📅 Día a día": dia_a_dia, "👀 Ver los campos": mirar,
               "🗂️ Administrar": administrar, "🎓 Aprender": aprender}).run()
