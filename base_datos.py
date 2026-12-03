"""
base_datos.py
-------------
Acá se guarda TODO lo que cargás: campos, lotes, recorridas, fotos,
usuarios y permisos.

Funciona de dos maneras, sola elige cuál:
  * EN TU COMPU: usa SQLite, una base que vive en el archivo agtech.db.
  * EN INTERNET: si en .streamlit/secrets.toml hay una línea
        DATABASE_URL = "postgresql://..."
    usa esa base en la nube (Supabase). Así los datos no se pierden
    y todos los empleados ven lo mismo.
Las fotos se guardan adentro de la base (achicadas), no como archivos sueltos.
"""

import hashlib
import io
import os
import secrets
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta
from urllib.parse import unquote, urlparse

import streamlit as st

CARPETA = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_BD = os.path.join(CARPETA, "agtech.db")
CARPETA_FOTOS = os.path.join(CARPETA, "fotos")  # solo para fotos viejas

MAX_INTENTOS = 5        # PIN mal puesto 5 veces seguidas...
MINUTOS_BLOQUEO = 15    # ...y ese usuario queda bloqueado 15 minutos


def url_nube():
    """Devuelve la dirección de la base en la nube, o None si no hay."""
    try:
        return st.secrets.get("DATABASE_URL")
    except Exception:
        return None  # no existe secrets.toml: usamos SQLite


# ------------------------------------------------------------------
# Conexión: una sola forma de hablar con SQLite o con la nube
# ------------------------------------------------------------------
_candado = threading.Lock()  # para que dos personas no usen la conexión a la vez
_ultimo_uso = 0.0


@st.cache_resource(show_spinner=False)
def _conexion_nube(url):
    """Abre UNA conexión a la nube y la reutiliza (abrir cada vez es lento)."""
    import pg8000.dbapi  # librería para hablar con PostgreSQL (la base de Supabase)

    u = urlparse(url)
    return pg8000.dbapi.connect(
        user=unquote(u.username), password=unquote(u.password),
        host=u.hostname, port=u.port or 5432,
        database=u.path.lstrip("/") or "postgres", ssl_context=True,
    )


class BD:
    """Se usa así:
        with BD() as bd:
            bd.filas("SELECT * FROM campos")
    Al salir del 'with' guarda los cambios solo."""

    def __enter__(self):
        self.url = url_nube()
        if self.url:
            _candado.acquire()
            try:
                self.con = _conexion_nube(self.url)
                # Si la conexión estuvo quieta un rato, puede haberse cortado:
                # la probamos y, si falla, abrimos una nueva.
                global _ultimo_uso
                if time.time() - _ultimo_uso > 60:
                    try:
                        self.con.cursor().execute("SELECT 1")
                    except Exception:
                        _conexion_nube.clear()
                        self.con = _conexion_nube(self.url)
                _ultimo_uso = time.time()
            except Exception:
                _candado.release()
                raise
        else:
            self.con = sqlite3.connect(ARCHIVO_BD)
            self.con.execute("PRAGMA foreign_keys = ON")
        return self

    def ejecutar(self, sql, parametros=()):
        if self.url:
            sql = sql.replace("?", "%s")  # PostgreSQL usa %s en vez de ?
        cursor = self.con.cursor()
        cursor.execute(sql, tuple(parametros))
        return cursor

    def filas(self, sql, parametros=()):
        """Devuelve una lista de diccionarios: [{"id": 1, "nombre": ...}, ...]"""
        cursor = self.ejecutar(sql, parametros)
        if cursor.description is None:
            return []
        columnas = [c[0] for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]

    def fila(self, sql, parametros=()):
        resultado = self.filas(sql, parametros)
        return resultado[0] if resultado else None

    def insertar(self, sql, parametros=()):
        """Inserta y devuelve el id nuevo."""
        return self.fila(sql + " RETURNING id", parametros)["id"]

    def __exit__(self, tipo_error, error, traza):
        try:
            if tipo_error is None:
                self.con.commit()
            else:
                self.con.rollback()
        except Exception:
            if self.url:
                _conexion_nube.clear()  # la conexión se cortó: la próxima vez se abre otra
        finally:
            if self.url:
                _candado.release()
            else:
                self.con.close()


# ------------------------------------------------------------------
# Tablas
# ------------------------------------------------------------------
TABLAS = """
CREATE TABLE IF NOT EXISTS usuarios (
    id ID_AUTO,
    nombre TEXT UNIQUE NOT NULL,
    pin_sal TEXT NOT NULL,
    pin_hash TEXT NOT NULL,
    es_dueno INTEGER DEFAULT 0,
    puede_editar_campos INTEGER DEFAULT 0,
    puede_cargar INTEGER DEFAULT 1,
    puede_usar_ia INTEGER DEFAULT 0,
    ve_todos_los_campos INTEGER DEFAULT 1,
    intentos INTEGER DEFAULT 0,
    bloqueado_hasta TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS campos (
    id ID_AUTO,
    nombre TEXT NOT NULL,
    lat REAL,
    lon REAL,
    notas TEXT DEFAULT '',
    hectareas REAL DEFAULT 0,
    borde TEXT DEFAULT '',      -- el contorno dibujado en el mapa (GeoJSON)
    perimetro REAL DEFAULT 0    -- en metros
);
CREATE TABLE IF NOT EXISTS lotes (
    id ID_AUTO,
    campo_id INTEGER NOT NULL REFERENCES campos(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    cultivo TEXT NOT NULL,
    variedad TEXT DEFAULT '',
    hectareas REAL DEFAULT 0,
    riego TEXT DEFAULT 'goteo'
);
CREATE TABLE IF NOT EXISTS recorridas (
    id ID_AUTO,
    lote_id INTEGER NOT NULL REFERENCES lotes(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    usuario TEXT DEFAULT '',
    estado INTEGER,
    sintomas TEXT DEFAULT '',
    lluvia_mm REAL,
    notas TEXT DEFAULT '',
    lectura_ia TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS fotos (
    id ID_AUTO,
    recorrida_id INTEGER NOT NULL REFERENCES recorridas(id) ON DELETE CASCADE,
    archivo TEXT DEFAULT '',
    datos BINARIO
);
CREATE TABLE IF NOT EXISTS diagnosticos (
    id ID_AUTO,
    lote_id INTEGER NOT NULL REFERENCES lotes(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    texto TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS permisos_campo (
    usuario_id INTEGER REFERENCES usuarios(id) ON DELETE CASCADE,
    campo_id INTEGER REFERENCES campos(id) ON DELETE CASCADE,
    PRIMARY KEY (usuario_id, campo_id)
);
CREATE TABLE IF NOT EXISTS tareas (
    id ID_AUTO,
    campo_id INTEGER NOT NULL REFERENCES campos(id) ON DELETE CASCADE,
    lote_id INTEGER REFERENCES lotes(id) ON DELETE SET NULL,
    fecha TEXT NOT NULL,
    tipo TEXT NOT NULL,
    detalle TEXT DEFAULT '',
    costo REAL DEFAULT 0,
    usuario TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pendientes (
    id ID_AUTO,
    creado TEXT DEFAULT '',
    datos TEXT NOT NULL
)
"""

# Tipos de tarea para el registro de trabajos
TIPOS_TAREA = {"riego": "💧 Riego", "poda": "✂️ Poda", "fumigacion": "🧴 Fumigación",
               "fertilizacion": "🌱 Fertilización", "cosecha": "🫒 Cosecha", "otro": "🔧 Otro"}

# En la nube, ninguna tabla se puede leer "desde afuera": solo la app (que entra
# como dueña de la base). La única excepción la maneja la función de Supabase
# que recibe las recorridas cargadas sin señal.
_SEGURIDAD_NUBE = [
    "ALTER TABLE campos ADD COLUMN IF NOT EXISTS hectareas DOUBLE PRECISION DEFAULT 0",
    "ALTER TABLE campos ADD COLUMN IF NOT EXISTS borde TEXT DEFAULT ''",
    "ALTER TABLE campos ADD COLUMN IF NOT EXISTS perimetro DOUBLE PRECISION DEFAULT 0",
] + [f"ALTER TABLE {t} ENABLE ROW LEVEL SECURITY" for t in
     ("usuarios", "campos", "lotes", "recorridas", "fotos", "diagnosticos", "permisos_campo", "tareas", "pendientes")] + [
    "REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon, authenticated",
]


@st.cache_resource(show_spinner=False)
def crear_tablas():
    """Crea las tablas la primera vez (si ya existen, no hace nada)."""
    with BD() as bd:
        if bd.url:  # PostgreSQL
            sql = (TABLAS.replace("ID_AUTO", "SERIAL PRIMARY KEY").replace("BINARIO", "BYTEA")
                   .replace(" REAL", " DOUBLE PRECISION"))  # más decimales para las coordenadas
        else:       # SQLite
            sql = TABLAS.replace("ID_AUTO", "INTEGER PRIMARY KEY").replace("BINARIO", "BLOB")
        for orden in sql.split(";"):
            bd.ejecutar(orden)
        if bd.url:
            for orden in _SEGURIDAD_NUBE:
                bd.ejecutar(orden)
        else:
            _actualizar_base_vieja(bd)


def _actualizar_base_vieja(bd):
    """Si tu agtech.db es de la primera versión, le agrega lo que le falta."""
    def columnas(tabla):
        return [c[1] for c in bd.ejecutar(f"PRAGMA table_info({tabla})").fetchall()]

    if "hectareas" not in columnas("campos"):
        bd.ejecutar("ALTER TABLE campos ADD COLUMN hectareas REAL DEFAULT 0")
    if "borde" not in columnas("campos"):
        bd.ejecutar("ALTER TABLE campos ADD COLUMN borde TEXT DEFAULT ''")
        bd.ejecutar("ALTER TABLE campos ADD COLUMN perimetro REAL DEFAULT 0")
    if "intentos" not in columnas("usuarios"):
        bd.ejecutar("ALTER TABLE usuarios ADD COLUMN intentos INTEGER DEFAULT 0")
        bd.ejecutar("ALTER TABLE usuarios ADD COLUMN bloqueado_hasta TEXT DEFAULT ''")
    if "datos" not in columnas("fotos"):
        bd.ejecutar("ALTER TABLE fotos ADD COLUMN datos BLOB")
        # Pasamos las fotos viejas (archivos en /fotos) adentro de la base
        for f in bd.filas("SELECT id, archivo FROM fotos"):
            ruta = os.path.join(CARPETA_FOTOS, f["archivo"] or "")
            if f["archivo"] and os.path.exists(ruta):
                with open(ruta, "rb") as archivo:
                    bd.ejecutar("UPDATE fotos SET datos=? WHERE id=?", (archivo.read(), f["id"]))


# ------------------------------------------------------------------
# Usuarios y PIN
# ------------------------------------------------------------------
def _hash_pin(pin, sal):
    """Nunca guardamos el PIN tal cual: guardamos una "huella" (hash)."""
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), sal.encode(), 100_000).hex()


def hay_usuarios():
    with BD() as bd:
        return bd.fila("SELECT COUNT(*) AS n FROM usuarios")["n"] > 0


def crear_usuario(nombre, pin, es_dueno=False):
    sal = secrets.token_hex(8)
    todo = 1 if es_dueno else 0  # el dueño puede todo
    with BD() as bd:
        bd.ejecutar(
            """INSERT INTO usuarios (nombre, pin_sal, pin_hash, es_dueno,
                   puede_editar_campos, puede_cargar, puede_usar_ia, ve_todos_los_campos)
               VALUES (?, ?, ?, ?, ?, 1, ?, 1)""",
            (nombre.strip(), sal, _hash_pin(pin, sal), todo, todo, todo))


def verificar_pin(nombre, pin):
    """Devuelve (usuario, mensaje). Si el PIN está mal, usuario es None.
    Después de varios intentos fallidos bloquea un rato (para que nadie
    pueda adivinar el PIN probando todos los números)."""
    with BD() as bd:
        u = bd.fila("SELECT * FROM usuarios WHERE LOWER(nombre) = LOWER(?)", (nombre.strip(),))
        if not u:
            return None, "Nombre o PIN incorrecto."
        ahora = datetime.now()
        if u["bloqueado_hasta"] and datetime.fromisoformat(u["bloqueado_hasta"]) > ahora:
            return None, f"Demasiados intentos. Probá de nuevo en {MINUTOS_BLOQUEO} minutos."
        if _hash_pin(pin, u["pin_sal"]) == u["pin_hash"]:
            bd.ejecutar("UPDATE usuarios SET intentos=0, bloqueado_hasta='' WHERE id=?", (u["id"],))
            return u, ""
        intentos = (u["intentos"] or 0) + 1
        bloqueo = ""
        if intentos >= MAX_INTENTOS:
            intentos, bloqueo = 0, (ahora + timedelta(minutes=MINUTOS_BLOQUEO)).isoformat()
        bd.ejecutar("UPDATE usuarios SET intentos=?, bloqueado_hasta=? WHERE id=?", (intentos, bloqueo, u["id"]))
        return None, "Nombre o PIN incorrecto."


def listar_usuarios():
    with BD() as bd:
        return bd.filas("SELECT * FROM usuarios ORDER BY es_dueno DESC, nombre")


def traer_usuario(usuario_id):
    if usuario_id is None:
        return None
    with BD() as bd:
        return bd.fila("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))


def guardar_permisos(usuario_id, editar, cargar, ia, ve_todo, campos_ids):
    with BD() as bd:
        bd.ejecutar("""UPDATE usuarios SET puede_editar_campos=?, puede_cargar=?,
                       puede_usar_ia=?, ve_todos_los_campos=? WHERE id=? AND es_dueno=0""",
                    (int(editar), int(cargar), int(ia), int(ve_todo), usuario_id))
        bd.ejecutar("DELETE FROM permisos_campo WHERE usuario_id = ?", (usuario_id,))
        for cid in campos_ids:
            bd.ejecutar("INSERT INTO permisos_campo VALUES (?, ?)", (usuario_id, cid))


def cambiar_pin(usuario_id, pin):
    sal = secrets.token_hex(8)
    with BD() as bd:
        bd.ejecutar("UPDATE usuarios SET pin_sal=?, pin_hash=?, intentos=0, bloqueado_hasta='' WHERE id=?",
                    (sal, _hash_pin(pin, sal), usuario_id))


def campos_permitidos(usuario_id):
    with BD() as bd:
        return [f["campo_id"] for f in bd.filas(
            "SELECT campo_id FROM permisos_campo WHERE usuario_id=?", (usuario_id,))]


def borrar_usuario(usuario_id):
    with BD() as bd:
        bd.ejecutar("DELETE FROM usuarios WHERE id = ? AND es_dueno = 0", (usuario_id,))


# ------------------------------------------------------------------
# Campos y lotes
# ------------------------------------------------------------------
def listar_campos(usuario=None):
    """Lista los campos. Si le pasás el usuario, solo los que puede ver."""
    with BD() as bd:
        filas = bd.filas("SELECT * FROM campos ORDER BY nombre")
    if usuario and not usuario["es_dueno"] and not usuario["ve_todos_los_campos"]:
        permitidos = campos_permitidos(usuario["id"])
        filas = [c for c in filas if c["id"] in permitidos]
    return filas


def guardar_campo(nombre, lat, lon, notas, campo_id=None, hectareas=0):
    with BD() as bd:
        if campo_id:
            bd.ejecutar("UPDATE campos SET nombre=?, lat=?, lon=?, notas=?, hectareas=? WHERE id=?",
                        (nombre, lat, lon, notas, hectareas, campo_id))
        else:
            bd.ejecutar("INSERT INTO campos (nombre, lat, lon, notas, hectareas) VALUES (?, ?, ?, ?, ?)",
                        (nombre, lat, lon, notas, hectareas))


def borrar_campo(campo_id):
    with BD() as bd:
        bd.ejecutar("DELETE FROM campos WHERE id = ?", (campo_id,))


def listar_lotes(campo_id=None):
    with BD() as bd:
        if campo_id:
            return bd.filas("SELECT * FROM lotes WHERE campo_id=? ORDER BY nombre", (campo_id,))
        return bd.filas("SELECT * FROM lotes ORDER BY nombre")


def guardar_borde(campo_id, borde, hectareas, perimetro):
    """Guarda el contorno dibujado del campo (o lo borra si borde es '') con sus hectáreas y perímetro."""
    with BD() as bd:
        bd.ejecutar("UPDATE campos SET borde=?, hectareas=?, perimetro=? WHERE id=?",
                    (borde, hectareas, perimetro, campo_id))


def guardar_lote(campo_id, nombre, cultivo, variedad, hectareas, riego, lote_id=None):
    with BD() as bd:
        if lote_id:
            bd.ejecutar("""UPDATE lotes SET campo_id=?, nombre=?, cultivo=?, variedad=?,
                           hectareas=?, riego=? WHERE id=?""",
                        (campo_id, nombre, cultivo, variedad, hectareas, riego, lote_id))
        else:
            bd.ejecutar("""INSERT INTO lotes (campo_id, nombre, cultivo, variedad, hectareas, riego)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (campo_id, nombre, cultivo, variedad, hectareas, riego))


def borrar_lote(lote_id):
    with BD() as bd:
        bd.ejecutar("DELETE FROM lotes WHERE id = ?", (lote_id,))


# ------------------------------------------------------------------
# Recorridas y fotos
# ------------------------------------------------------------------
def achicar_foto(contenido):
    """Achica la foto (máx. 1600 px) para que ocupe poco lugar en la base."""
    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(contenido))).convert("RGB")
    img.thumbnail((1600, 1600))
    salida = io.BytesIO()
    img.save(salida, format="JPEG", quality=80)
    return salida.getvalue()


def guardar_recorrida(lote_id, fecha, usuario, estado, sintomas, lluvia_mm, notas, lectura_ia="", fotos=()):
    with BD() as bd:
        rid = bd.insertar(
            """INSERT INTO recorridas (lote_id, fecha, usuario, estado, sintomas, lluvia_mm, notas, lectura_ia)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (lote_id, fecha, usuario, estado, ",".join(sintomas), lluvia_mm, notas, lectura_ia))
        for contenido in fotos:
            bd.ejecutar("INSERT INTO fotos (recorrida_id, archivo, datos) VALUES (?, '', ?)",
                        (rid, achicar_foto(contenido)))
    return rid


def listar_recorridas(lote_id, limite=50, con_fotos=True):
    """Devuelve las recorridas, cada una con sus fotos (como bytes)."""
    with BD() as bd:
        filas = bd.filas("SELECT * FROM recorridas WHERE lote_id=? ORDER BY fecha DESC, id DESC LIMIT ?",
                         (lote_id, limite))
        for f in filas:
            f["sintomas"] = [s for s in (f["sintomas"] or "").split(",") if s]
            f["fotos"] = []
            if con_fotos:
                f["fotos"] = [bytes(r["datos"]) for r in bd.filas(
                    "SELECT datos FROM fotos WHERE recorrida_id=? ORDER BY id", (f["id"],)) if r["datos"]]
    return filas


def borrar_recorrida(recorrida_id):
    with BD() as bd:
        bd.ejecutar("DELETE FROM recorridas WHERE id = ?", (recorrida_id,))


def guardar_diagnostico(lote_id, texto):
    with BD() as bd:
        bd.ejecutar("INSERT INTO diagnosticos (lote_id, fecha, texto) VALUES (?, ?, ?)",
                    (lote_id, date.today().isoformat(), texto))


def listar_diagnosticos(lote_id):
    with BD() as bd:
        return bd.filas("SELECT * FROM diagnosticos WHERE lote_id=? ORDER BY id DESC", (lote_id,))


# ------------------------------------------------------------------
# Tareas (riego, poda, fumigación, cosecha...) con su costo
# ------------------------------------------------------------------
def guardar_tarea(campo_id, lote_id, fecha, tipo, detalle, costo, usuario):
    with BD() as bd:
        bd.ejecutar("""INSERT INTO tareas (campo_id, lote_id, fecha, tipo, detalle, costo, usuario)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (campo_id, lote_id, fecha, tipo, detalle, costo or 0, usuario))


def listar_tareas(campo_id, desde=None, hasta=None):
    """Tareas de un campo (con el nombre del lote si tiene), de la más nueva a la más vieja."""
    sql = """SELECT t.*, l.nombre AS lote FROM tareas t LEFT JOIN lotes l ON l.id = t.lote_id
             WHERE t.campo_id = ?"""
    parametros = [campo_id]
    if desde:
        sql += " AND t.fecha >= ?"
        parametros.append(desde)
    if hasta:
        sql += " AND t.fecha <= ?"
        parametros.append(hasta)
    with BD() as bd:
        return bd.filas(sql + " ORDER BY t.fecha DESC, t.id DESC", parametros)


def borrar_tarea(tarea_id):
    with BD() as bd:
        bd.ejecutar("DELETE FROM tareas WHERE id = ?", (tarea_id,))


def recorridas_del_campo(campo_id, desde, hasta):
    """Recorridas de todos los lotes de un campo entre dos fechas (sin fotos)."""
    with BD() as bd:
        filas = bd.filas("""SELECT r.*, l.nombre AS lote FROM recorridas r JOIN lotes l ON l.id = r.lote_id
                            WHERE l.campo_id = ? AND r.fecha >= ? AND r.fecha <= ?
                            ORDER BY r.fecha, r.id""", (campo_id, desde, hasta))
    for f in filas:
        f["sintomas"] = [s for s in (f["sintomas"] or "").split(",") if s]
    return filas


# ------------------------------------------------------------------
# Lo que se cargó SIN SEÑAL en el celular
# ------------------------------------------------------------------
# El celular guarda la recorrida o la tarea y, cuando vuelve la señal, la manda
# a una "bandeja de entrada" (tabla pendientes). Cada vez que alguien abre la
# app, se revisa la bandeja: si el nombre y el PIN están bien, se guarda.
def _pin_correcto(u, pin):
    return _hash_pin(str(pin), u["pin_sal"]) == u["pin_hash"]


def procesar_pendientes():
    """Pasa lo cargado sin señal a la base. Devuelve cuántas cosas se guardaron."""
    import base64
    import json

    if not url_nube():
        return 0
    with BD() as bd:
        pendientes = bd.filas("SELECT id, datos FROM pendientes ORDER BY id LIMIT 30")
    guardadas = 0
    for p in pendientes:
        try:
            d = json.loads(p["datos"])
            with BD() as bd:
                u = bd.fila("SELECT * FROM usuarios WHERE LOWER(nombre) = LOWER(?)", (str(d.get("nombre", "")).strip(),))
            campos_ok = {c["id"] for c in listar_campos(u)} if u else set()
            campo_id = int(d.get("campo_id") or 0)
            if u and _pin_correcto(u, d.get("pin", "")) and u["puede_cargar"] and campo_id in campos_ok:
                lote_id = int(d["lote_id"]) if d.get("lote_id") else None
                if lote_id and lote_id not in {l["id"] for l in listar_lotes(campo_id)}:
                    lote_id = None  # ese lote no es de ese campo
                if d.get("tipo") == "recorrida" and lote_id:
                    fotos = [base64.b64decode(f.split(",")[-1]) for f in d.get("fotos", [])[:6]]
                    guardar_recorrida(lote_id, d["fecha"], u["nombre"], int(d.get("estado") or 3),
                                      [s for s in d.get("sintomas", []) if isinstance(s, str)],
                                      float(d.get("lluvia_mm") or 0) or None,
                                      (d.get("notas") or "") + "  (cargada sin señal)", fotos=fotos)
                    guardadas += 1
                elif d.get("tipo") == "tarea" and d.get("tipo_tarea") in TIPOS_TAREA:
                    guardar_tarea(campo_id, lote_id, d["fecha"], d["tipo_tarea"],
                                  (d.get("detalle") or "") + "  (cargada sin señal)",
                                  float(d.get("costo") or 0), u["nombre"])
                    guardadas += 1
        except Exception:
            pass  # si algo vino mal, se descarta para no trabar la bandeja
        with BD() as bd:
            bd.ejecutar("DELETE FROM pendientes WHERE id = ?", (p["id"],))
    return guardadas
