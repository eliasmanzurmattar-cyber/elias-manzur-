"""Página: reporte mensual en PDF de un campo (para guardar o mandar por WhatsApp)."""

import calendar
from datetime import date, timedelta

import streamlit as st
from fpdf import FPDF

import base_datos as bd
import clima
from cultivos import ESTADOS, RIEGOS, SINTOMAS, nombre_cultivo
from paginas.ayuda import explicar
from paginas.comun import tiene_ubicacion, usuario
from paginas.tareas import plata

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def limpio(texto):
    """El PDF usa letras comunes: sacamos emojis y símbolos raros (las tildes y la ñ quedan)."""
    return str(texto).encode("latin-1", "ignore").decode("latin-1").strip()


def clima_del_mes(campo, desde, hasta):
    """Lluvia y temperaturas reales del mes (o lo que va del mes)."""
    if not tiene_ubicacion(campo):
        return None
    hasta = min(hasta, date.today() - timedelta(days=1))
    if hasta < desde:
        return None
    try:
        if (date.today() - hasta).days > 6:
            dias = clima.historial(campo["lat"], campo["lon"], desde, hasta)
        else:  # el archivo histórico tarda unos días: usamos los datos recientes
            dias = [d for d in clima.pronostico(campo["lat"], campo["lon"])["pasado"]
                    if desde.isoformat() <= d["fecha"] <= hasta.isoformat()]
    except Exception:
        return None
    dias = [d for d in dias if d["tmax"] is not None]
    if not dias:
        return None
    return {"lluvia": sum(d["lluvia"] for d in dias), "tmax": max(d["tmax"] for d in dias),
            "tmin": min(d["tmin"] for d in dias), "heladas": sum(1 for d in dias if d["tmin"] <= 0),
            "dias": len(dias)}


def armar_pdf(campo, anio, mes):
    desde = date(anio, mes, 1)
    hasta = date(anio, mes, calendar.monthrange(anio, mes)[1])
    lotes = bd.listar_lotes(campo["id"])
    recorridas = bd.recorridas_del_campo(campo["id"], desde.isoformat(), hasta.isoformat())
    tareas = list(reversed(bd.listar_tareas(campo["id"], desde.isoformat(), hasta.isoformat())))
    tiempo = clima_del_mes(campo, desde, hasta)

    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(46, 107, 46)
    pdf.cell(0, 10, "AgTech - Reporte mensual", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 8, limpio(f"{campo['nombre']} - {MESES[mes - 1]} {anio}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 6, limpio(f"Generado el {date.today():%d/%m/%Y} por {usuario()['nombre']}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)

    def titulo(texto):
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_fill_color(230, 240, 230)
        pdf.cell(0, 8, limpio(texto), fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)

    def linea(texto):
        pdf.multi_cell(0, 5.5, limpio(texto), new_x="LMARGIN", new_y="NEXT")

    titulo("1. El campo")
    if tiene_ubicacion(campo):
        linea(f"Ubicación: {campo['lat']}, {campo['lon']}")
    linea(f"Superficie aproximada: {campo['hectareas'] or 0:g} ha")
    if lotes:
        for l in lotes:
            linea(f"- Lote {l['nombre']}: {nombre_cultivo(l['cultivo'])} {l['variedad'] or ''}, "
                  f"{l['hectareas']:g} ha, {RIEGOS.get(l['riego'], '')}")
    else:
        linea("Todavía no tiene lotes cargados.")

    titulo("2. Clima del mes")
    if tiempo:
        linea(f"Lluvia total: {tiempo['lluvia']:.0f} mm  |  Máxima: {tiempo['tmax']:.1f} °C  |  "
              f"Mínima: {tiempo['tmin']:.1f} °C  |  Días con helada: {tiempo['heladas']}  "
              f"({tiempo['dias']} días con datos)")
    else:
        linea("Sin datos de clima para este mes.")

    titulo(f"3. Recorridas ({len(recorridas)})")
    if not recorridas:
        linea("No hubo recorridas cargadas.")
    for r in recorridas:
        problemas = ", ".join(SINTOMAS.get(s, s) for s in r["sintomas"]) or "sin problemas"
        estado = limpio(ESTADOS.get(r["estado"], ""))
        linea(f"{r['fecha']} - {r['lote']} - {estado} - {problemas}"
              + (f" - Lluvia {r['lluvia_mm']:g} mm" if r["lluvia_mm"] else "") + f" ({r['usuario']})")
        if r["notas"]:
            pdf.set_text_color(90, 90, 90)
            linea(f"     {r['notas']}")
            pdf.set_text_color(0, 0, 0)

    titulo(f"4. Tareas y costos ({len(tareas)})")
    if not tareas:
        linea("No hubo tareas cargadas.")
    else:
        pdf.set_font("Helvetica", "B", 9)
        anchos = (22, 28, 30, 75, 30)
        for ancho, texto in zip(anchos, ("Fecha", "Tarea", "Lote", "Detalle", "Costo")):
            pdf.cell(ancho, 7, texto, border=1)
        pdf.ln()
        pdf.set_font("Helvetica", "", 9)
        for t in tareas:
            fila = (t["fecha"], bd.TIPOS_TAREA.get(t["tipo"], t["tipo"]), t["lote"] or "Todo el campo",
                    (t["detalle"] or "")[:55], plata(t["costo"] or 0))
            for ancho, texto in zip(anchos, fila):
                pdf.cell(ancho, 6, limpio(texto), border=1)
            pdf.ln()
        total = sum(t["costo"] or 0 for t in tareas)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(155, 7, "TOTAL DEL MES", border=1)
        pdf.cell(30, 7, plata(total), border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        por_tipo = {}
        for t in tareas:
            por_tipo[t["tipo"]] = por_tipo.get(t["tipo"], 0) + (t["costo"] or 0)
        pdf.ln(2)
        linea("Por tipo: " + "  |  ".join(f"{limpio(bd.TIPOS_TAREA.get(k, k))}: {plata(v)}" for k, v in por_tipo.items()))
        if campo["hectareas"]:
            linea(f"Costo por hectárea: {plata(total / campo['hectareas'])}")

    return bytes(pdf.output())


def mostrar():
    st.title("📄 Reporte mensual")
    st.caption("Un resumen del mes por campo: clima, recorridas, tareas y costos. "
               "Se descarga en PDF para guardarlo o compartirlo.")
    explicar("reporte")
    campos = bd.listar_campos(usuario())
    if not campos:
        st.info("Todavía no hay campos.")
        return
    campo = st.selectbox("Campo", campos, format_func=lambda c: c["nombre"])
    hoy = date.today()
    c1, c2 = st.columns(2)
    mes = c1.selectbox("Mes", range(1, 13), index=hoy.month - 1, format_func=lambda m: MESES[m - 1].capitalize())
    anio = c2.number_input("Año", min_value=2020, max_value=hoy.year + 1, value=hoy.year, step=1)

    if st.button("📄 Armar el reporte", type="primary"):
        with st.spinner("Armando el PDF..."):
            st.session_state["reporte_pdf"] = armar_pdf(campo, int(anio), mes)
            st.session_state["reporte_nombre"] = limpio(f"Reporte {campo['nombre']} {MESES[mes - 1]} {anio}.pdf")
    if st.session_state.get("reporte_pdf"):
        st.download_button("⬇️ Descargar PDF", st.session_state["reporte_pdf"],
                           file_name=st.session_state["reporte_nombre"], mime="application/pdf")
