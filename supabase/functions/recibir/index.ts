// Función de Supabase "recibir"
// ------------------------------
// Recibe lo que se cargó SIN SEÑAL en el celular y lo deja en la tabla
// "pendientes" (una bandeja de entrada). No guarda nada directo en los
// campos: la app completa revisa el nombre y el PIN y recién ahí lo pasa.
// Se instala en Supabase › Edge Functions, con "Verify JWT" APAGADO.
import postgres from "npm:postgres@3.4.5";

const sql = postgres(Deno.env.get("SUPABASE_DB_URL")!, { prepare: false, max: 1 });
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return new Response("Solo POST", { status: 405, headers: CORS });

  const texto = await req.text();
  if (texto.length > 15_000_000) return new Response("Muy grande", { status: 413, headers: CORS });
  try {
    const d = JSON.parse(texto);
    if (!d.nombre || !d.pin || !["recorrida", "tarea"].includes(d.tipo)) throw new Error("faltan datos");
  } catch {
    return new Response("Datos incorrectos", { status: 400, headers: CORS });
  }
  await sql`INSERT INTO pendientes (creado, datos) VALUES (${new Date().toISOString()}, ${texto})`;
  return new Response(JSON.stringify({ ok: true }), { headers: { ...CORS, "Content-Type": "application/json" } });
});
