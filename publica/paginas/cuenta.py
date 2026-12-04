"""Página: los datos de la cuenta del dueño y cambiar la contraseña."""

import streamlit as st

import base_datos as bd
from paginas.ayuda import explicar


def mostrar():
    st.title("🔑 Mi cuenta")
    explicar("cuenta")
    datos = bd.datos_cuenta()
    st.write(f"**Nombre:** {datos['nombre']}")
    st.write(f"**Email:** {datos['email']}")
    st.info("🔒 Tus datos son privados: solo vos y los empleados que agregues en **👷 Mis empleados** "
            "pueden verlos. Tus empleados entran con este email, su nombre y su PIN.")

    st.subheader("Cambiar la contraseña")
    with st.form("cambiar_clave", clear_on_submit=True):
        actual = st.text_input("Contraseña actual", type="password")
        nueva = st.text_input("Contraseña nueva (mínimo 8 letras o números)", type="password")
        nueva2 = st.text_input("Repetí la contraseña nueva", type="password")
        if st.form_submit_button("Cambiar contraseña", type="primary"):
            if nueva != nueva2:
                st.error("Las dos contraseñas nuevas no son iguales.")
            else:
                error = bd.cambiar_clave(actual, nueva)
                if error:
                    st.error(error)
                else:
                    st.success("¡Listo! La próxima vez entrá con la contraseña nueva.")
