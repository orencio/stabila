const scope = self.registration.scope;
const prefix = `stabila-shell:${encodeURIComponent(scope)}:`;
const cacheName = `${prefix}0.3.2+m0`;
const index = new URL("index.html", scope).href;
const shell = new Set(
  ["index.html", "manifest.webmanifest", "icon-192.png", "icon-512.png"]
    .map(path => new URL(path, scope).href)
);

self.addEventListener("install", event => {
  event.waitUntil((async () => {
    const cache = await caches.open(cacheName);
    await cache.addAll([...shell].map(url =>
      new Request(url, { cache: "reload", redirect: "error", mode: "same-origin" })
    ));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", event => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names
      .filter(name => name.startsWith(prefix) && name !== cacheName)
      .map(name => caches.delete(name)));
    await self.clients.claim();
  })());
});

async function networkFirst(request, key) {
  const response = await fetch(request, { cache: "no-cache" }).catch(() => null);
  if (!response || response.status >= 500) {
    const cached = await caches.match(key, { cacheName }).catch(() => null);
    return cached || response || Response.error();
  }
  if (response.status === 200 && response.type === "basic" && !response.redirected) {
    try {
      const cache = await caches.open(cacheName);
      await cache.put(key, response.clone());
    } catch {
      // Storage limits must not prevent online use.
    }
  }
  return response;
}

self.addEventListener("fetch", event => {
  const request = event.request;
  const key = request.url === scope ? index : request.url;
  if (request.method === "GET" && shell.has(key) && !request.headers.has("range")) {
    event.respondWith(networkFirst(request, key));
  }
});
