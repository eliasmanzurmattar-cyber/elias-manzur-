"""Página (solo el dueño): agregar personas y decidir qué puede hacer cada una."""

import streamlit as st

import base_datos as bd
from paginas.ayuda import explicar


def mostrar():
    st.title("👷 Mis empleados")
    st.caption("Solo vos (el dueño) ves esta página.")
    explicar("permisos")
    st.info(f"📲 Tus empleados entran desde la pestaña **👷 Soy empleado** con: el email de tu cuenta "
            f"(**{bd.datos_cuenta()['email']}**), su nombre y el PIN que les des acá.")

    with st.expander("➕ Agregar una persona"):
        with st.form("nueva_persona", clear_on_submit=True):
            nombre = st.text_input("Nombre")
            pin = st.text_input("PIN para esa persona (4 a 8 números)", type="password")
            if st.form_submit_button("Agregar", type="primary"):
                nombres = [u["nombre"].lower() for u in bd.listar_usuarios()]
                if not nombre.strip() or not pin.isdigit() or not 4 <= len(pin) <= 8:
                    st.error("Poné un nombre y un PIN de 4 a 8 números.")
                elif nombre.strip().lower() in nombres:
                    st.error("Ya hay alguien con ese nombre.")
                else:
                    bd.crear_usuario(nombre, pin)
                    st.success(f"Listo. Pasale el PIN a {nombre}.")
                    st.rerun()

    campos = bd.listar_campos()
    for u in bd.listar_usuarios():
        if u["es_dueno"]:
            continue
        with st.container(border=True):
            st.markdown(f"**👤 {u['nombre']}**")
            with st.form(f"permisos_{u['id']}"):
                c1, c2 = st.columns(2)
                cargar = c1.checkbox("Cargar recorridas y fotos", value=bool(u["puede_cargar"]))
                editar = c1.checkbox("Crear y editar campos y lotes", value=bool(u["puede_editar_campos"]))
                usar_ia = False  # en la app pública no hay IA
                ve_todo = c2.checkbox("Ver todos los campos", value=bool(u["ve_todos_los_campos"]))
                permitidos = bd.campos_permitidos(u["id"])
                elegidos = st.multiselect(
                    "Si no ve todos, ¿qué campos puede ver?", [c["id"] for c in campos],
                    default=[c for c in permitidos if c in [x["id"] for x in campos]],
                    format_func=lambda cid: next(c["nombre"] for c in campos if c["id"] == cid))
                if st.form_submit_button("💾 Guardar permisos"):
                    bd.guardar_permisos(u["id"], editar, cargar, usar_ia, ve_todo, elegidos)
                    st.success("Guardado.")
            with st.expander("Cambiar su PIN (si se lo olvidó)"):
                nuevo = st.text_input("PIN nuevo (4 a 8 números)", type="password", key=f"pin_{u['id']}")
                if st.button("Cambiar PIN", key=f"cambiar_{u['id']}"):
                    if nuevo.isdigit() and 4 <= len(nuevo) <= 8:
                        bd.cambiar_pin(u["id"], nuevo)
                        st.success("PIN cambiado.")
                    else:
                        st.error("El PIN tiene que tener de 4 a 8 números.")
            if st.checkbox(f"Quiero quitar a {u['nombre']} de la app", key=f"conf_quitar_{u['id']}"):
                if st.button(f"🗑️ Quitar a {u['nombre']}", key=f"quitar_{u['id']}"):
                    bd.borrar_usuario(u["id"])
                    st.rerun()
