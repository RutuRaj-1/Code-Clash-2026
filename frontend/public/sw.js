/* JANSETU AI 2.0 Service Worker — Public Shell & Catalogue Only (Never Private Citizen Data) */
const SHELL_CACHE = "jansetu-shell-v1";
const PUBLIC_CAT_CACHE = "jansetu-public-cat-v1";
const SHELL_ASSETS = ["/", "/index.html", "/manifest.webmanifest", "/icons/icon.svg"];

const FORBIDDEN_API_PREFIXES = [
  "/api/v1/sessions",
  "/api/v1/eligibility",
  "/api/v1/documents",
  "/api/v1/plans",
  "/api/v1/copilot",
  "/api/v1/speech",
  "/api/v1/discovery",
  "/api/v1/shortlist",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_ASSETS))
  );
});

self.addEventListener("activate", (event) => {
  const allowed = new Set([SHELL_CACHE, PUBLIC_CAT_CACHE]);
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => !allowed.has(k)).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("message", (event) => {
  if (event.data && event.data.type === "SKIP_WAITING") {
    self.skipWaiting();
  }
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // NEVER cache authenticated or private citizen endpoints
  if (
    req.headers.has("Authorization") ||
    req.headers.has("X-Session-Id") ||
    FORBIDDEN_API_PREFIXES.some((prefix) => url.pathname.startsWith(prefix))
  ) {
    return;
  }

  // Public catalogue GETs: network-first with bounded public cache fallback
  if (
    url.pathname.startsWith("/api/v1/catalogue/schemes") ||
    url.pathname.startsWith("/api/v1/catalogue/services")
  ) {
    event.respondWith(
      fetch(req)
        .then((resp) => {
          if (resp.ok) {
            const copy = resp.clone();
            caches.open(PUBLIC_CAT_CACHE).then((c) => c.put(req, copy));
          }
          return resp;
        })
        .catch(() => caches.match(req))
    );
    return;
  }

  // Navigation requests: network-first with app-shell fallback
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req).catch(() => caches.match("/index.html"))
    );
    return;
  }

  // Static assets: cache-first with background refresh
  event.respondWith(
    caches.match(req).then((cached) => {
      const net = fetch(req)
        .then((resp) => {
          if (resp.ok) {
            const copy = resp.clone();
            caches.open(SHELL_CACHE).then((c) => c.put(req, copy));
          }
          return resp;
        })
        .catch(() => cached);
      return cached || net;
    })
  );
});
