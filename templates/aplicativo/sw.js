// Service worker do app da Lumi · versão {{ versao }}
// Páginas: rede primeiro, cópia guardada se cair a conexão, e a tela "sem conexão" por último.
// Arquivos estáticos: cópia guardada na hora e atualização em segundo plano.
const CACHE = "lumi-v{{ versao }}";
const PRECACHE = {{ precache|safe }};
const OFFLINE = "{{ offline }}";
const NUNCA = ["/painel/", "/admin/", "/whatsapp/", "/app/push/", "/assistente/"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((nomes) => Promise.all(nomes.filter((n) => n.startsWith("lumi-") && n !== CACHE).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin || NUNCA.some((p) => url.pathname.startsWith(p))) return;

  if (req.mode === "navigate") {
    e.respondWith(
      fetch(req)
        .then((resp) => {
          if (resp.ok && !url.search) caches.open(CACHE).then((c) => c.put(req, resp.clone()));
          return resp;
        })
        .catch(() => caches.match(req, { ignoreSearch: true }).then((r) => r || caches.match(OFFLINE)))
    );
    return;
  }

  if (url.pathname.startsWith("/static/") || url.pathname.startsWith("/media/")) {
    e.respondWith(
      caches.open(CACHE).then((c) =>
        c.match(req, { ignoreSearch: true }).then((guardado) => {
          const rede = fetch(req).then((resp) => {
            if (resp.ok) c.put(req, resp.clone());
            return resp;
          }).catch(() => guardado);
          return guardado || rede;
        })
      )
    );
  }
});

self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = { corpo: e.data && e.data.text() }; }
  e.waitUntil(
    self.registration.showNotification(d.titulo || "Lumi · Nexo", {
      body: d.corpo || "Seu pedido tem novidade.",
      icon: "{% load static %}{% static 'aplicativo/icones/lumi-192.png' %}",
      badge: "{% static 'aplicativo/icones/lumi-badge.png' %}",
      tag: d.tag || "lumi",
      renotify: true,
      data: { url: d.url || "/oficina/rastreio/" },
    })
  );
});

self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const alvo = new URL(e.notification.data.url, self.location.origin).href;
  e.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((janelas) => {
      for (const j of janelas) {
        if ("focus" in j) { j.navigate(alvo); return j.focus(); }
      }
      return self.clients.openWindow(alvo);
    })
  );
});
