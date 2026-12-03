"""
despertar.py
------------
Lo usa GitHub cada 6 horas (ver .github/workflows/despertar.yml) para que la
app de Streamlit no se duerma: la abre con un navegador invisible y, si dice
"Yes, get this app back up!", toca el botón.
"""

from playwright.sync_api import sync_playwright

APP = "https://agtech-manzur.streamlit.app"

with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page()
    pagina.goto(APP, timeout=90_000)
    pagina.wait_for_timeout(8_000)
    boton = pagina.get_by_role("button", name="Yes, get this app back up")
    if boton.count():
        print("Estaba dormida: la despierto.")
        boton.first.click()
        pagina.wait_for_timeout(60_000)
    else:
        print("Estaba despierta.")
    # Esperamos a que cargue la pantalla de ingreso (así también se usa la base de datos)
    try:
        pagina.frame_locator("iframe").get_by_text("PIN").first.wait_for(timeout=90_000)
        print("La app respondió bien.")
    except Exception:
        print("No vi la pantalla de ingreso (puede estar cargando todavía).")
    navegador.close()
