"""
ia.py
-----
La parte de Inteligencia Artificial (Claude, de Anthropic).
Es OPCIONAL y PAGA: cada consulta cuesta unos centavos de dólar.
Para usarla necesitás una "clave de API" de https://console.anthropic.com
guardada en el archivo .streamlit/secrets.toml así:

    ANTHROPIC_API_KEY = "sk-ant-..."

Si no hay clave, la app funciona igual pero sin IA.
"""

import base64
import io
import os

import streamlit as st
from PIL import Image

MODELO = "claude-opus-5-5"

INSTRUCCIONES = (
    "Sos un agrónomo argentino que ayuda a productores sin formación técnica. "
    "Respondé en español rioplatense, con frases cortas y palabras simples. "
    "Decí qué ves, qué puede ser (de lo más probable a lo menos), y qué hacer hoy, "
    "en pasos concretos. Si hace falta un producto químico, recomendá consultar "
    "a un ingeniero agrónomo antes de aplicar. Si no estás seguro, decilo."
)


def leer_clave():
    """Busca la clave primero en secrets.toml y después en las variables de Windows."""
    try:
        if "ANTHROPIC_API_KEY" in st.secrets:
            return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        pass  # no existe el archivo secrets.toml
    return os.environ.get("ANTHROPIC_API_KEY")


def hay_ia():
    return bool(leer_clave())


def foto_para_ia(bytes_foto):
    """Achica la foto (máx. 1500 px) y la convierte a JPEG en base64,
    que es el formato que entiende la IA."""
    img = Image.open(io.BytesIO(bytes_foto)).convert("RGB")
    img.thumbnail((1500, 1500))
    salida = io.BytesIO()
    img.save(salida, format="JPEG", quality=85)
    return base64.standard_b64encode(salida.getvalue()).decode("utf-8")


def preguntar(texto, fotos=None):
    """Le manda a Claude un texto y (si hay) fotos. Devuelve la respuesta en texto."""
    clave = leer_clave()
    if not clave:
        return "⚠️ La IA no está activada: falta la clave de API (mirá el archivo LEEME.md)."

    import anthropic  # lo importamos acá para que la app ande aunque no esté instalado

    contenido = []
    for f in fotos or []:
        contenido.append({"type": "image",
                          "source": {"type": "base64", "media_type": "image/jpeg", "data": foto_para_ia(f)}})
    contenido.append({"type": "text", "text": texto})

    cliente = anthropic.Anthropic(api_key=clave)
    try:
        respuesta = cliente.beta.messages.create(
            model=MODELO,
            max_tokens=16000,
            system=INSTRUCCIONES,
            output_config={"effort": "medium"},
            # Si el modelo no quiere responder algo, prueba solo con otro modelo.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{"role": "user", "content": contenido}],
        )
    except anthropic.AuthenticationError:
        return "⚠️ La clave de API no es válida. Revisá el archivo .streamlit/secrets.toml."
    except anthropic.RateLimitError:
        return "⚠️ Demasiadas consultas seguidas. Esperá un minuto y probá de nuevo."
    except anthropic.APIConnectionError:
        return "⚠️ No hay conexión a internet."
    except anthropic.APIStatusError as error:
        return f"⚠️ Error de la IA ({error.status_code}). Probá más tarde."

    if respuesta.stop_reason == "refusal":
        return "⚠️ La IA no pudo responder esta consulta."
    # La respuesta viene en "bloques"; juntamos los que son texto.
    return "\n".join(b.text for b in respuesta.content if b.type == "text").strip()


def leer_foto(bytes_foto, cultivo):
    return preguntar(f"Esta es una foto de un lote de {cultivo}. ¿Qué ves? ¿Hay algún problema "
                     "(plagas, hongos, falta de agua, helada, granizo)? ¿Qué hago?", [bytes_foto])
