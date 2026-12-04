-- esquema.sql — la base de la app PÚBLICA (para cualquier productor)
-- ------------------------------------------------------------------
-- Todo vive en un "esquema" aparte llamado publica: no se mezcla con los datos
-- de la app de Elias (que están en el esquema public).
--
-- Cada fila tiene cuenta_id. La base de datos misma (no la app) se encarga de que
-- cada cuenta vea SOLO sus filas: es la "seguridad a nivel de fila" (RLS).
-- La app avisa qué cuenta está usando con:  SELECT set_config('app.cuenta', '7', false)
-- Las órdenes terminan con dos puntos y coma seguidos (así las separa el script que las ejecuta).

CREATE SCHEMA IF NOT EXISTS publica;;

CREATE TABLE IF NOT EXISTS publica.cuentas (
    id SERIAL PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    pass_sal TEXT NOT NULL,
    pass_hash TEXT NOT NULL,
    creada TEXT DEFAULT '',
    intentos INTEGER DEFAULT 0,
    bloqueado_hasta TEXT DEFAULT ''
);;

CREATE TABLE IF NOT EXISTS publica.usuarios (
    id SERIAL PRIMARY KEY,
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    pin_sal TEXT NOT NULL,
    pin_hash TEXT NOT NULL,
    es_dueno INTEGER DEFAULT 0,
    puede_editar_campos INTEGER DEFAULT 0,
    puede_cargar INTEGER DEFAULT 1,
    puede_usar_ia INTEGER DEFAULT 0,
    ve_todos_los_campos INTEGER DEFAULT 1,
    intentos INTEGER DEFAULT 0,
    bloqueado_hasta TEXT DEFAULT ''
);;
CREATE UNIQUE INDEX IF NOT EXISTS usuarios_nombre_por_cuenta ON publica.usuarios (cuenta_id, LOWER(nombre));;

CREATE TABLE IF NOT EXISTS publica.campos (
    id SERIAL PRIMARY KEY,
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    lat DOUBLE PRECISION,
    lon DOUBLE PRECISION,
    notas TEXT DEFAULT '',
    hectareas DOUBLE PRECISION DEFAULT 0,
    borde TEXT DEFAULT '',
    perimetro DOUBLE PRECISION DEFAULT 0
);;

CREATE TABLE IF NOT EXISTS publica.lotes (
    id SERIAL PRIMARY KEY,
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    campo_id INTEGER NOT NULL REFERENCES publica.campos(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    cultivo TEXT NOT NULL,
    variedad TEXT DEFAULT '',
    hectareas DOUBLE PRECISION DEFAULT 0,
    riego TEXT DEFAULT 'goteo'
);;

CREATE TABLE IF NOT EXISTS publica.recorridas (
    id SERIAL PRIMARY KEY,
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    lote_id INTEGER NOT NULL REFERENCES publica.lotes(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    usuario TEXT DEFAULT '',
    estado INTEGER,
    sintomas TEXT DEFAULT '',
    lluvia_mm DOUBLE PRECISION,
    notas TEXT DEFAULT '',
    lectura_ia TEXT DEFAULT ''
);;

CREATE TABLE IF NOT EXISTS publica.fotos (
    id SERIAL PRIMARY KEY,
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    recorrida_id INTEGER NOT NULL REFERENCES publica.recorridas(id) ON DELETE CASCADE,
    archivo TEXT DEFAULT '',
    datos BYTEA
);;

CREATE TABLE IF NOT EXISTS publica.diagnosticos (
    id SERIAL PRIMARY KEY,
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    lote_id INTEGER NOT NULL REFERENCES publica.lotes(id) ON DELETE CASCADE,
    fecha TEXT NOT NULL,
    texto TEXT NOT NULL
);;

CREATE TABLE IF NOT EXISTS publica.permisos_campo (
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    usuario_id INTEGER REFERENCES publica.usuarios(id) ON DELETE CASCADE,
    campo_id INTEGER REFERENCES publica.campos(id) ON DELETE CASCADE,
    PRIMARY KEY (usuario_id, campo_id)
);;

CREATE TABLE IF NOT EXISTS publica.tareas (
    id SERIAL PRIMARY KEY,
    cuenta_id INTEGER NOT NULL DEFAULT NULLIF(current_setting('app.cuenta', true), '')::int
              REFERENCES publica.cuentas(id) ON DELETE CASCADE,
    campo_id INTEGER NOT NULL REFERENCES publica.campos(id) ON DELETE CASCADE,
    lote_id INTEGER REFERENCES publica.lotes(id) ON DELETE SET NULL,
    fecha TEXT NOT NULL,
    tipo TEXT NOT NULL,
    detalle TEXT DEFAULT '',
    costo DOUBLE PRECISION DEFAULT 0,
    usuario TEXT DEFAULT ''
);;

-- ---------------- Seguridad: cada cuenta ve solo lo suyo ----------------
DO $$
DECLARE t TEXT;
BEGIN
  FOREACH t IN ARRAY ARRAY['usuarios','campos','lotes','recorridas','fotos','diagnosticos','permisos_campo','tareas'] LOOP
    EXECUTE format('ALTER TABLE publica.%I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE publica.%I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('DROP POLICY IF EXISTS solo_mi_cuenta ON publica.%I', t);
    EXECUTE format($p$CREATE POLICY solo_mi_cuenta ON publica.%I
                     USING (cuenta_id = NULLIF(current_setting('app.cuenta', true), '')::int)
                     WITH CHECK (cuenta_id = NULLIF(current_setting('app.cuenta', true), '')::int)$p$, t);
  END LOOP;
END $$;;

ALTER TABLE publica.cuentas ENABLE ROW LEVEL SECURITY;;
ALTER TABLE publica.cuentas FORCE ROW LEVEL SECURITY;;
DROP POLICY IF EXISTS solo_mi_cuenta ON publica.cuentas;;
CREATE POLICY solo_mi_cuenta ON publica.cuentas
    USING (id = NULLIF(current_setting('app.cuenta', true), '')::int);;

-- ---------------- Entrar y crear cuenta ----------------
-- Antes de entrar todavía no se sabe la cuenta, así que estas funciones
-- (que corren con permisos especiales) hacen SOLO lo justo: buscar por email y crear.
CREATE OR REPLACE FUNCTION publica.cuenta_para_entrar(p_email TEXT)
RETURNS TABLE (id INT, nombre TEXT, pass_sal TEXT, pass_hash TEXT, intentos INT, bloqueado_hasta TEXT)
LANGUAGE sql SECURITY DEFINER SET search_path = publica AS $$
    SELECT c.id, c.nombre, c.pass_sal, c.pass_hash, c.intentos, c.bloqueado_hasta
    FROM publica.cuentas c WHERE c.email = LOWER(TRIM(p_email))
$$;;

CREATE OR REPLACE FUNCTION publica.anotar_intento(p_id INT, p_intentos INT, p_bloqueo TEXT)
RETURNS VOID LANGUAGE sql SECURITY DEFINER SET search_path = publica AS $$
    UPDATE publica.cuentas SET intentos = p_intentos, bloqueado_hasta = p_bloqueo WHERE id = p_id
$$;;

CREATE OR REPLACE FUNCTION publica.crear_cuenta(p_email TEXT, p_nombre TEXT, p_sal TEXT, p_hash TEXT, p_creada TEXT)
RETURNS INT LANGUAGE sql SECURITY DEFINER SET search_path = publica AS $$
    INSERT INTO publica.cuentas (email, nombre, pass_sal, pass_hash, creada)
    VALUES (LOWER(TRIM(p_email)), TRIM(p_nombre), p_sal, p_hash, p_creada) RETURNING id
$$;;

REVOKE ALL ON SCHEMA publica FROM PUBLIC;;
REVOKE ALL ON ALL TABLES IN SCHEMA publica FROM PUBLIC, anon, authenticated;;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA publica FROM PUBLIC, anon, authenticated
