# 🌱 AgTech en Python — Guía paso a paso

Esta es una versión de AgTech hecha en Python que corre **en tu computadora**.
No toca la app que ya tenés en Claude: son dos cosas separadas.

## Qué hace
- **Campos y lotes**: nombre, cultivo (olivo, vid, frutales, granos, hortalizas, cualquier otro), variedad, hectáreas y riego. Todo se puede editar.
- **Mapa**: cada campo ubicado en el mapa del mundo (clic en el mapa o coordenadas) con link a Google Maps.
- **Cargar recorrida**: 4 pasos guiados, con fotos (subidas o con la cámara) y lectura de la foto con IA.
- **Alertas**: sequía, exceso de lluvia, helada, granizo y viento, calor, hongos y plagas, cada una con **qué hacer**.
- **Clima**: ahora, próximos 7 días, últimos 3 meses e historial de años anteriores (Open-Meteo, gratis).
- **Guías de cultivo** y **Diagnóstico con IA**.
- **Personas y permisos**: solo el dueño decide qué puede hacer cada persona y qué campos ve.

## Paso 1 — Python (ya lo tenés ✅)
Tu computadora ya tiene Python 3.15. Para comprobarlo, abrí **PowerShell**
(tecla Windows, escribí `powershell`, Enter) y escribí:

```
py --version
```

## Paso 2 — Instalar las librerías (una sola vez)
En PowerShell, andá a esta carpeta y pedile a Python que instale lo que usa la app:

```
cd "$env:USERPROFILE\OneDrive\Documentos\agtche\agtech-python"
py -m pip install -r requirements.txt
```

Tarda unos minutos. Todo lo que instala es gratis.

## Paso 3 — Abrir la app
Hacé **doble clic en `iniciar.bat`**, o en PowerShell (dentro de la carpeta):

```
py -m streamlit run app.py
```

Se abre el navegador en `http://localhost:8501`. La primera vez te pide crear tu usuario de **dueño** con un PIN.
Para cerrar la app, cerrá la ventana negra.

## Usarla desde el celular (en tu casa)
1. La compu tiene que estar prendida, con `iniciar.bat` abierto.
2. El celular tiene que estar conectado al **mismo WiFi** que la compu.
3. En el celular abrí Safari o Chrome y entrá a la dirección que aparece en la ventana negra como
   **Network URL** (por ejemplo `http://192.168.100.171:8501`).
4. Si no carga: en la compu, en Configuración › Red e Internet › Wi-Fi › tu red, poné el perfil en **Privada**,
   y si Windows pregunta por Python, tocá **Permitir** en redes privadas.

## Paso 4 (opcional) — Activar la IA
La IA (leer fotos y diagnóstico) usa Claude y **es paga**: cada consulta cuesta unos centavos de dólar.
1. Creá una cuenta en https://console.anthropic.com y cargá crédito.
2. Creá una "API key" (empieza con `sk-ant-`).
3. En esta carpeta, creá una carpeta llamada `.streamlit` y adentro un archivo `secrets.toml` con esta línea:
   ```
   ANTHROPIC_API_KEY = "sk-ant-...tu clave..."
   ```
4. Cerrá y volvé a abrir la app. **No compartas nunca ese archivo.**

## Dónde está cada cosa (para cuando quieras tocar el código)
| Archivo | Qué hace |
|---|---|
| `app.py` | Arranca la app, pide el PIN y arma el menú |
| `base_datos.py` | Guarda todo en `agtech.db` (SQLite) |
| `cultivos.py` | Datos de cada cultivo, guías y **qué hacer** en cada alerta |
| `clima.py` | Pide el clima a Open-Meteo y calcula las alertas |
| `ia.py` | Habla con la IA (opcional) |
| `paginas/` | Una página del menú por archivo |
| `fotos/` | Las fotos que subís |

**Para agregar un cultivo nuevo:** abrí `cultivos.py`, copiá el bloque de `"olivo"`, cambiale el nombre y los números, y agregá su guía en `GUIAS`.

**Copia de seguridad:** copiá el archivo `agtech.db` y la carpeta `fotos/`.
