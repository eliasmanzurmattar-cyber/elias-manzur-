"""Página: diagnóstico de un lote con IA (usa recorridas, clima y fotos)."""

import streamlit as st

import base_datos as bd
import clima
import ia
from cultivos import ESTADOS, RIEGOS, SINTOMAS, nombre_cultivo
from paginas.ayuda import explicar
from paginas.comun import elegir_lote, tiene_ubicacion


def armar_contexto(campo, lote):
    """Escribe en texto todo lo que sabemos del lote, para dárselo a la IA."""
    partes = [f"Cultivo: {nombre_cultivo(lote['cultivo'])} {lote['variedad']}".strip(),
              f"Hectáreas: {lote['hectareas']}", f"Riego: {RIEGOS.get(lote['riego'])}"]
    if tiene_ubicacion(campo):
        partes.append(f"Ubicación: {campo['lat']}, {campo['lon']}")
        try:
            c = clima.pronostico(campo["lat"], campo["lon"])
            lluvia30 = sum(d["lluvia"] for d in c["pasado"][-30:])
            partes.append(f"Lluvia últimos 30 días: {lluvia30:.0f} mm")
            partes.append("Pronóstico: " + "; ".join(
                f"{d['fecha']} máx {d['tmax']} mín {d['tmin']} lluvia {d['lluvia']} mm" for d in c["futuro"][:7]))
        except Exception:
            pass
    for r in bd.listar_recorridas(lote["id"], 5):
        partes.append(f"Recorrida {r['fecha']}: {ESTADOS.get(r['estado'], '')}; "
                      f"problemas: {', '.join(SINTOMAS.get(s, s) for s in r['sintomas']) or 'ninguno'}; "
                      f"notas: {r['notas']}")
    return "\n".join(partes)


def mostrar():
    st.title("🤖 Diagnóstico con IA")
    explicar("diagnostico")
    if not ia.hay_ia():
        st.warning("La IA no está activada. Necesita una clave de API de Anthropic (es paga, unos centavos "
                   "por consulta). Las instrucciones están en el archivo **LEEME.md**.")
        return

    campo, lote = elegir_lote("diag")
    if not lote:
        return
    pregunta = st.text_area("¿Qué te preocupa? (opcional)", placeholder="Ej: las hojas de abajo se ponen amarillas")
    fotos = st.file_uploader("Fotos (opcional)", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
    usar_ultimas = st.checkbox("Incluir las fotos de la última recorrida", value=True)

    if st.button("Pedir diagnóstico", type="primary"):
        imagenes = [f.getvalue() for f in fotos or []]
        recorridas = bd.listar_recorridas(lote["id"], 1)
        if usar_ultimas and recorridas:
            imagenes += recorridas[0]["fotos"][:3]
        texto = ("Hacé un diagnóstico de este lote.\n\n" + armar_contexto(campo, lote)
                 + (f"\n\nPregunta del productor: {pregunta}" if pregunta else ""))
        with st.spinner("La IA está pensando..."):
            respuesta = ia.preguntar(texto, imagenes[:5])
        if not respuesta.startswith("⚠️"):
            bd.guardar_diagnostico(lote["id"], respuesta)
        st.markdown(respuesta)

    st.divider()
    st.subheader("Diagnósticos anteriores")
    for d in bd.listar_diagnosticos(lote["id"]):
        with st.expander(d["fecha"]):
            st.markdown(d["texto"])
