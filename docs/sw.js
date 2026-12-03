// sw.js — "service worker": guarda la mini app en el celular para que abra SIN SEÑAL.
// Si cambiás algo de la mini app, subí el número de VERSION para que se actualice.
const VERSION = "agtech-v1";
const ARCHIVOS = ["./", "./index.html", "./manifest.json", "./icono-180.png", "./icono-192.png", "./icono-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(ARCHIVOS)));
  self.skipWaiting();
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((claves) =>
    Promise.all(claves.filter((k) => k !== VERSION).map((k) => caches.delete(k)))));
  self.clients.claim();
});

// Primero intenta internet (para tener lo último); si no hay señal, usa lo guardado.
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET" || !e.request.url.startsWith(self.location.origin)) return;
  e.respondWith(
    fetch(e.request)
      .then((r) => { const copia = r.clone(); caches.open(VERSION).then((c) => c.put(e.request, copia)); return r; })
      .catch(() => caches.match(e.request, { ignoreSearch: true }).then((r) => r || caches.match("./index.html")))
  );
});
