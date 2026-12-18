// Menu móvel, abas e assistente virtual da loja.
(function () {
  const menuBtn = document.getElementById("menu-btn");
  const menu = document.getElementById("menu-movel");
  if (menuBtn) menuBtn.addEventListener("click", () => {
    const aberto = menu.classList.toggle("aberto");
    menuBtn.setAttribute("aria-expanded", aberto);
  });

  // Abas acessíveis (role=tab / tabpanel)
  document.querySelectorAll("[role=tablist]").forEach((lista) => {
    const abas = [...lista.querySelectorAll("[role=tab]")];
    abas.forEach((aba) => aba.addEventListener("click", () => {
      abas.forEach((a) => {
        a.setAttribute("aria-selected", a === aba);
        document.getElementById(a.getAttribute("aria-controls")).hidden = a !== aba;
      });
    }));
  });

  // ---------- Chat ----------
  const botao = document.getElementById("chat-botao");
  const janela = document.getElementById("chat");
  if (!botao || !janela) return;
  const msgs = document.getElementById("chat-msgs");
  const form = document.getElementById("chat-form");
  const campo = form.querySelector("input");
  const csrf = document.querySelector("meta[name=csrf-token]").content;
  const url = janela.dataset.url;

  function bolha(texto, classe) {
    const b = document.createElement("div");
    b.className = "bolha " + classe;
    b.textContent = texto;
    msgs.appendChild(b);
    msgs.scrollTop = msgs.scrollHeight;
    return b;
  }

  // A conversa fica em standby: minimizar o chat ou trocar de página não a apaga.
  // Ela só recomeça pelo botão "Reiniciar" ou quando o cliente confirma um pedido.
  const SAUDACAO = "Olá! Sou a Lumi, assistente virtual da Nexo. Como posso ajudar?";
  let carregando = null;
  let pendente = null; // bolha "digitando" de uma resposta que começou na página anterior

  function buscarHistorico() {
    return fetch(janela.dataset.historico, { headers: { Accept: "application/json" } }).then((r) => r.json());
  }

  function carregarConversa() {
    if (carregando) return carregando;
    if (!janela.dataset.conversa) return (carregando = Promise.resolve());
    carregando = buscarHistorico()
      .then((dados) => {
        if (msgs.children.length) return; // o cliente já começou a falar nesta página
        const lista = dados.mensagens || [];
        lista.forEach((m) => {
          if (!msgs.children.length) bolha(SAUDACAO, "bot");
          bolha(m.texto, m.papel === "cliente" ? "eu" : "bot");
        });
        // Trocou de página enquanto a Lumi respondia: espera a resposta chegar
        if (lista.length && lista[lista.length - 1].papel === "cliente") aguardarResposta(lista.length, 0);
      })
      .catch(() => {});
    return carregando;
  }

  let geracao = 0; // muda a cada "Reiniciar", para descartar esperas da conversa antiga

  function aguardarResposta(total, tentativa, ger = geracao) {
    if (ger !== geracao) return;
    if (!pendente) pendente = bolha("digitando…", "bot digitando");
    if (tentativa > 20) { pendente.remove(); pendente = null; return; }
    setTimeout(() => {
      if (ger !== geracao) return;
      buscarHistorico().then((dados) => {
        if (ger !== geracao) return;
        const lista = dados.mensagens || [];
        if (lista.length > total && lista[lista.length - 1].papel === "assistente") {
          pendente.remove(); pendente = null;
          lista.slice(total).forEach((m) => bolha(m.texto, m.papel === "cliente" ? "eu" : "bot"));
        } else aguardarResposta(total, tentativa + 1, ger);
      }).catch(() => aguardarResposta(total, tentativa + 1, ger));
    }, 1500);
  }

  async function abrir(aberto) {
    janela.classList.toggle("aberto", aberto);
    botao.setAttribute("aria-expanded", aberto);
    if (aberto) {
      await carregarConversa();
      if (!msgs.children.length) bolha(SAUDACAO, "bot");
      msgs.scrollTop = msgs.scrollHeight;
      campo.focus();
    }
  }
  botao.addEventListener("click", () => abrir(!janela.classList.contains("aberto")));
  document.getElementById("chat-fechar").addEventListener("click", () => abrir(false));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") abrir(false); });
  carregarConversa();

  document.getElementById("chat-reiniciar").addEventListener("click", async () => {
    if (!confirm("Reiniciar o atendimento? A conversa atual será apagada.")) return;
    try {
      await fetch(janela.dataset.reiniciar, { method: "POST", headers: { "X-CSRFToken": csrf } });
    } catch (e) { /* mesmo offline, limpa a tela */ }
    janela.dataset.conversa = "";
    carregando = null;
    geracao++;
    pendente = null;
    msgs.textContent = "";
    bolha(SAUDACAO, "bot");
    campo.focus();
  });

  async function enviar(texto) {
    texto = texto.trim();
    if (!texto) return;
    await carregarConversa();
    if (!janela.dataset.conversa) {
      try { // abre a conversa no servidor antes da primeira mensagem (garante o cookie de sessão)
        await fetch(janela.dataset.historico, { method: "POST", headers: { "X-CSRFToken": csrf } });
        janela.dataset.conversa = "1";
      } catch (e) { /* segue; a mensagem abre a conversa */ }
    }
    bolha(texto, "eu");
    campo.value = "";
    const espera = bolha("digitando…", "bot digitando");
    try {
      const r = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
        body: JSON.stringify({ mensagem: texto }),
      });
      const dados = await r.json();
      espera.remove();
      bolha(dados.resposta || "Desculpe, tive um problema. Tente de novo.", "bot");
    } catch (e) {
      espera.remove();
      bolha("Sem conexão agora. Tente de novo ou fale conosco pelo WhatsApp.", "bot");
    }
  }
  form.addEventListener("submit", (e) => { e.preventDefault(); enviar(campo.value); });
  document.querySelectorAll("[data-sugestao]").forEach((b) => b.addEventListener("click", () => enviar(b.dataset.sugestao)));
})();

// ---------- Carrossel automático do topo ----------
(function () {
  const raiz = document.querySelector(".carrossel");
  if (!raiz) return;
  const trilho = raiz.querySelector(".carrossel-trilho");
  const slides = [...trilho.children];
  const pontos = [...raiz.querySelectorAll(".carrossel-pontos button")];
  const intervalo = +raiz.dataset.intervalo || 3500;
  let atual = 0, timer;

  function ir(i) {
    atual = (i + slides.length) % slides.length;
    trilho.style.transform = `translateX(-${atual * 100}%)`;
    slides.forEach((s, k) => {
      const ativo = k === atual;
      s.toggleAttribute("aria-hidden", !ativo);
      s.tabIndex = ativo ? 0 : -1;
    });
    pontos.forEach((p, k) => p.setAttribute("aria-selected", k === atual));
  }
  // Avança sozinho; qualquer interação recomeça a contagem de 3,5 s
  function reiniciar() { clearInterval(timer); timer = setInterval(() => ir(atual + 1), intervalo); }
  function mover(i) { ir(i); reiniciar(); }

  raiz.querySelector(".anterior").addEventListener("click", () => mover(atual - 1));
  raiz.querySelector(".proximo").addEventListener("click", () => mover(atual + 1));
  pontos.forEach((p, k) => p.addEventListener("click", () => mover(k)));
  raiz.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") mover(atual - 1);
    if (e.key === "ArrowRight") mover(atual + 1);
  });

  // Deslizar com o dedo no celular e no tablet
  let x0 = null;
  trilho.addEventListener("pointerdown", (e) => { x0 = e.clientX; });
  trilho.addEventListener("pointerup", (e) => {
    if (x0 === null) return;
    const dx = e.clientX - x0; x0 = null;
    if (Math.abs(dx) > 40) {
      mover(atual + (dx < 0 ? 1 : -1));
      trilho.dataset.arrastou = "1";
      setTimeout(() => delete trilho.dataset.arrastou, 60);
    }
  });
  trilho.addEventListener("click", (e) => { if (trilho.dataset.arrastou) e.preventDefault(); });

  document.addEventListener("visibilitychange", () => (document.hidden ? clearInterval(timer) : reiniciar()));
  ir(0); reiniciar();
})();

// Fecha o menu da conta ao clicar fora ou com Esc
document.addEventListener("click", (e) => {
  document.querySelectorAll(".conta-menu[open]").forEach((m) => { if (!m.contains(e.target)) m.open = false; });
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") document.querySelectorAll(".conta-menu[open]").forEach((m) => { m.open = false; });
});
