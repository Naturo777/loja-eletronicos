// App da Lumi: service worker, instalação, pedidos guardados no aparelho e avisos push.
// Os pedidos (código + e-mail) ficam só neste aparelho, no localStorage.
(function () {
  const meta = document.querySelector('meta[name="app-urls"]');
  if (!meta) return;
  const urls = meta.dataset;
  const csrfMeta = document.querySelector("meta[name=csrf-token]");
  const csrf = csrfMeta ? csrfMeta.content : "";
  const CHAVE = "nexo-pedidos";
  const instalado = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);

  // ---------- service worker ----------
  let registro = null;
  if ("serviceWorker" in navigator) {
    registro = navigator.serviceWorker.register(urls.sw, { scope: "/" }).catch(() => null);
  }

  // ---------- pedidos guardados ----------
  function lerPedidos() {
    try { return JSON.parse(localStorage.getItem(CHAVE)) || []; } catch (_) { return []; }
  }
  function gravarPedidos(lista) {
    try { localStorage.setItem(CHAVE, JSON.stringify(lista.slice(0, 20))); } catch (_) { /* modo privado */ }
  }
  function guardarPedido(codigo, email) {
    if (!codigo || !email) return;
    const lista = lerPedidos().filter((p) => p.codigo.toUpperCase() !== codigo.toUpperCase());
    lista.unshift({ codigo: codigo.toUpperCase(), email });
    gravarPedidos(lista);
  }
  function esquecerPedido(codigo) {
    gravarPedidos(lerPedidos().filter((p) => p.codigo !== codigo));
  }
  async function postar(url, corpo) {
    const r = await fetch(url, {
      method: "POST", headers: { "Content-Type": "application/json", "X-CSRFToken": csrf }, body: JSON.stringify(corpo),
    });
    const j = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(j.erro || "Não consegui falar com a loja agora.");
    return j;
  }

  // ---------- avisos push ----------
  function base64ParaBytes(b64) {
    const pad = "=".repeat((4 - (b64.length % 4)) % 4);
    const bin = atob((b64 + pad).replace(/-/g, "+").replace(/_/g, "/"));
    return Uint8Array.from(bin, (c) => c.charCodeAt(0));
  }
  let chavePush = null;
  async function pushDisponivel() {
    if (chavePush !== null) return chavePush;
    try {
      const j = await fetch(urls.pushChave).then((r) => r.json());
      chavePush = j.ativo ? j.chave : "";
    } catch (_) { chavePush = ""; }
    return chavePush;
  }
  function motivoSemPush() {
    if (ios && !instalado) return "No iPhone e no iPad, os avisos funcionam com o app na Tela de Início: toque em Compartilhar e depois em Adicionar à Tela de Início.";
    if (!("serviceWorker" in navigator) || !("PushManager" in window)) return "Este navegador não recebe avisos. Tente pelo Chrome, Edge, Firefox ou Safari atualizado.";
    return "";
  }
  async function ativarAvisos(pedidos) {
    const motivo = motivoSemPush();
    if (motivo) throw new Error(motivo);
    const chave = await pushDisponivel();
    if (!chave) throw new Error("Os avisos ainda não estão ligados nesta loja.");
    const permissao = await Notification.requestPermission();
    if (permissao !== "granted") throw new Error("Os avisos estão bloqueados. Libere as notificações deste site nas configurações do aparelho.");
    const reg = await navigator.serviceWorker.ready;
    let inscricao = await reg.pushManager.getSubscription();
    if (!inscricao) inscricao = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: base64ParaBytes(chave) });
    return postar(urls.pushInscrever, { inscricao: inscricao.toJSON(), pedidos });
  }
  async function desativarAvisos(codigo) {
    if (!("serviceWorker" in navigator)) return;
    const reg = await navigator.serviceWorker.ready;
    const inscricao = await reg.pushManager.getSubscription();
    if (inscricao) await postar(urls.pushCancelar, { endpoint: inscricao.endpoint, codigos: [codigo] });
  }

  const SINO = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0"/></svg>';

  function botaoAvisos(pedido, nota, ligado) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn-avisos";
    const pintar = (on) => {
      b.setAttribute("aria-pressed", String(on));
      b.innerHTML = SINO + (on ? "Avisos ligados" : "Avisar quando mudar");
    };
    pintar(!!ligado);
    b.addEventListener("click", async () => {
      b.disabled = true;
      nota.textContent = "";
      try {
        if (b.getAttribute("aria-pressed") === "true") {
          await desativarAvisos(pedido.codigo);
          pintar(false);
          nota.textContent = "Pronto, não aviso mais sobre esse pedido.";
        } else {
          await ativarAvisos([{ codigo: pedido.codigo, email: pedido.email }]);
          pintar(true);
          nota.textContent = "Combinado! Aviso aqui quando o pedido mudar de etapa.";
        }
      } catch (e) {
        nota.textContent = e.message;
      } finally {
        b.disabled = false;
      }
    });
    return b;
  }

  // ---------- "Seus pedidos" (área de rastreio) ----------
  async function desenharMeusPedidos(caixa) {
    const guardados = lerPedidos();
    if (!guardados.length) { caixa.hidden = true; return; }
    let dados = [];
    try {
      dados = (await postar(urls.pedidos, { pedidos: guardados })).pedidos;
    } catch (_) {
      dados = guardados.map((p) => ({ ...p, status_texto: "sem conexão", url: null }));
    }
    const lista = caixa.querySelector(".mp-lista");
    lista.innerHTML = "";
    const temPush = !!(await pushDisponivel()) || (ios && !instalado);
    dados.forEach((p) => {
      const li = document.createElement("li");
      li.className = "mp-item";
      const cod = document.createElement(p.url ? "a" : "span");
      cod.className = "mp-cod";
      cod.textContent = p.codigo;
      if (p.url) cod.href = p.url;
      const st = document.createElement("span");
      st.className = "mp-status" + (p.status === "cancelado" ? " cancelado" : "");
      st.textContent = p.status_texto;
      li.append(cod, st);
      const det = document.createElement("p");
      det.className = "mp-detalhe";
      det.textContent = p.ultimo_evento
        ? `Correios: ${p.ultimo_evento}`
        : p.status === "entregue" ? `Pedido de ${p.criado_em}` : p.previsao ? `Previsão de entrega ${p.previsao}` : "";
      if (det.textContent) li.append(det);
      const acoes = document.createElement("div");
      acoes.className = "mp-acoes";
      const nota = document.createElement("p");
      nota.className = "mp-nota";
      nota.setAttribute("role", "status");
      if (temPush && p.url && !["entregue", "cancelado"].includes(p.status)) acoes.append(botaoAvisos(p, nota, p.avisos));
      const esquecer = document.createElement("button");
      esquecer.type = "button";
      esquecer.className = "btn-esquecer";
      esquecer.textContent = "Tirar da lista";
      esquecer.addEventListener("click", () => { esquecerPedido(p.codigo); li.remove(); if (!lista.children.length) caixa.hidden = true; });
      acoes.append(esquecer);
      li.append(acoes, nota);
      lista.append(li);
    });
    caixa.hidden = false;
  }

  document.querySelectorAll("[data-guardar-pedido]").forEach((el) => guardarPedido(el.dataset.codigo, el.dataset.email));
  document.querySelectorAll("[data-meus-pedidos]").forEach(desenharMeusPedidos);
  document.querySelectorAll("[data-avisos-pedido]").forEach(async (caixa) => {
    if (!(await pushDisponivel()) && !(ios && !instalado)) return;
    const pedido = { codigo: caixa.dataset.codigo, email: caixa.dataset.email };
    const nota = document.createElement("p");
    nota.className = "mp-nota";
    nota.setAttribute("role", "status");
    caixa.append(botaoAvisos(pedido, nota, false), nota);
    caixa.hidden = false;
  });

  // ---------- instalar ----------
  const botoes = [...document.querySelectorAll("[data-instalar]")];
  let pedidoInstalacao = null;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    pedidoInstalacao = e;
    botoes.forEach((b) => { b.hidden = false; });
  });
  window.addEventListener("appinstalled", () => { botoes.forEach((b) => { b.hidden = true; }); });
  if (ios && !instalado) botoes.forEach((b) => { b.hidden = false; });

  function dicaIos() {
    let d = document.getElementById("dica-ios");
    if (!d) {
      d = document.createElement("div");
      d.id = "dica-ios";
      d.className = "dica-ios";
      d.setAttribute("role", "dialog");
      d.setAttribute("aria-label", "Como instalar no iPhone ou iPad");
      d.innerHTML = '<p>Para instalar: toque em <strong>Compartilhar</strong> <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3M8 7l4-4 4 4M6 11H5v10h14V11h-1"/></svg> e depois em <strong>Adicionar à Tela de Início</strong>.</p>'
        + '<button type="button" aria-label="Fechar"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>';
      d.querySelector("button").addEventListener("click", () => { d.hidden = true; });
      document.body.append(d);
    }
    d.hidden = false;
  }
  botoes.forEach((b) => b.addEventListener("click", async () => {
    if (pedidoInstalacao) {
      pedidoInstalacao.prompt();
      await pedidoInstalacao.userChoice;
      pedidoInstalacao = null;
      botoes.forEach((x) => { x.hidden = true; });
    } else if (ios) {
      dicaIos();
    }
  }));

  window.LumiApp = { guardarPedido, lerPedidos, ativarAvisos, registro };
})();
