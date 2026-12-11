"""
despertar.py
------------
Lo usa GitHub cada 6 horas (ver .github/workflows/despertar.yml) para que las
dos apps de Streamlit no se duerman: las abre con un navegador invisible y, si
dicen "Yes, get this app back up!", tocan el botón.
"""

from playwright.sync_api import sync_playwright

# app -> texto que aparece en su pantalla de ingreso cuando cargó bien
APPS = {
    "https://agtech-manzur.streamlit.app": "PIN",
    "https://agtech-campo.streamlit.app": "Crear cuenta nueva",
}


def cargo_bien(pagina, texto, espera_ms):
    """Busca el texto en la página y en todos sus marcos (Streamlit usa un iframe)."""
    pasos = espera_ms // 5_000
    for _ in range(pasos):
        for marco in pagina.frames:
            try:
                if marco.get_by_text(texto).count():
                    return True
            except Exception:
                pass
        pagina.wait_for_timeout(5_000)
    return False


with sync_playwright() as p:
    navegador = p.chromium.launch()
    for app, texto in APPS.items():
        pagina = navegador.new_page()
        try:
            pagina.goto(app, timeout=90_000)
            pagina.wait_for_timeout(8_000)
            boton = pagina.get_by_role("button", name="Yes, get this app back up")
            if boton.count():
                print(app, "estaba dormida: la despierto.")
                boton.first.click()
                pagina.wait_for_timeout(30_000)
            else:
                print(app, "estaba despierta.")
            if cargo_bien(pagina, texto, 120_000):
                print(app, "respondió bien.")
            else:
                print(app, "no mostró la pantalla de ingreso (puede estar cargando todavía).")
        except Exception as e:
            print(app, "error al abrirla:", e)
        finally:
            pagina.close()
    navegador.close()
