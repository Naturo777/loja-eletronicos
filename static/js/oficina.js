// Oficina da Lumi: o atendimento guiado da Nexo.
// Mesma esteira da Cake: saudação → nome → escolha dos produtos → revisão na tela
// holográfica → confirmação → pagamento. Fora dos botões, a Lumi responde pela API do chat.
(function () {
  const dados = JSON.parse(document.getElementById("dados-oficina").textContent);
  const csrf = document.querySelector("meta[name=csrf-token]").content;
  const $ = (id) => document.getElementById(id);
  const msgs = $("msgs"), opcoes = $("opcoes"), form = $("form"), campo = $("campo");
  const lumi = $("lumi"), balaoTexto = $("balao-texto"), balaoVoce = $("balao-voce");
  const holos = [...document.querySelectorAll("[data-holo]")];
  const holoMovel = document.querySelector("[data-holo-movel]");
  const reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const brl = (v) => "R$ " + v.toFixed(2).replace(".", ",").replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const semAcento = (t) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

  // ---------- estado ----------
  const estado = {
    passo: "nome", nome: "", itens: [], uf: "", confirmado: false, pausado: false,
    produto: null, categoria: null,
  };

  const UFS = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split(" ");
  const PALAVROES = ["porra", "caralho", "merda", "puta", "foda", "fdp", "arrombad", "cuzao", "buceta", "viado", "otario", "babaca", "idiota", "imbecil", "desgraca"];
  const temPalavrao = (t) => {
    const s = semAcento(t);
    return PALAVROES.some((p) => new RegExp("\\b" + p).test(s));
  };

  // ---------- Lumi ----------
  const lumis = [...document.querySelectorAll("[data-lumi]")];
  function humor(h) { lumis.forEach((l) => { l.dataset.humor = h; }); }
  (function agendarPiscada() {
    setTimeout(() => {
      if (lumi.dataset.humor === "ocioso") {
        lumis.forEach((l) => l.classList.add("piscando"));
        setTimeout(() => lumis.forEach((l) => l.classList.remove("piscando")), 150);
      }
      agendarPiscada();
    }, 2800 + Math.random() * 3000);
  })();

  function falar(texto, voce) {
    balaoTexto.textContent = texto;
    balaoVoce.hidden = !voce;
    if (voce) balaoVoce.textContent = "Você: " + voce;
    const balao = $("balao");
    balao.classList.remove("saltou");
    void balao.offsetWidth;
    balao.classList.add("saltou");
  }

  function bolha(texto, quem) {
    const b = document.createElement("div");
    b.className = "msg " + quem;
    b.textContent = texto;
    msgs.appendChild(b);
    msgs.scrollTop = msgs.scrollHeight;
    return b;
  }

  let ultimaFalaCliente = "";
  function lumiDiz(textos, opts) {
    const lista = Array.isArray(textos) ? textos : [textos];
    lista.forEach((t) => bolha(t, "lumi"));
    falar(lista.join("\n\n"), ultimaFalaCliente);
    mostrarOpcoes(opts || []);
  }

  function clienteDiz(texto) {
    ultimaFalaCliente = texto;
    bolha(texto, "eu");
  }

  // ---------- respostas rápidas ----------
  function mostrarOpcoes(lista) {
    opcoes.innerHTML = "";
    lista.forEach((o) => {
      let el;
      if (o.href) {
        el = document.createElement("a");
        el.href = o.href;
      } else {
        el = document.createElement("button");
        el.type = "button";
        el.addEventListener("click", () => {
          if (!o.silencioso) clienteDiz(o.rotulo);
          o.acao();
        });
      }
      el.className = "opcao" + (o.produto ? " opcao-produto" : "") + (o.principal ? " principal" : "");
      if (o.produto) {
        const p = o.produto;
        el.innerHTML = `<img src="${p.imagem}" alt="" loading="lazy"><span class="op-nome"></span><span class="op-preco"></span>`;
        el.querySelector(".op-nome").textContent = p.nome;
        el.querySelector(".op-preco").textContent = p.estoque ? brl(p.preco) : "Esgotado";
        if (!p.estoque) el.disabled = true;
      } else {
        el.textContent = o.rotulo;
      }
      opcoes.appendChild(el);
    });
  }

  // ---------- tela holográfica ----------
  function contas() {
    const subtotal = estado.itens.reduce((s, i) => s + i.preco * i.quantidade, 0);
    let frete = null;
    if (estado.uf) {
      frete = subtotal >= dados.frete.gratisAPartir ? 0 : (dados.frete.porUf[estado.uf] ?? dados.frete.padrao);
    }
    const total = subtotal + (frete || 0);
    return { subtotal, frete, total, pix: total * 0.95 };
  }

  function desenharHolo() {
    const c = contas();
    const titulo = estado.nome ? `Pedido de ${estado.nome}` : "Tela de pedidos";
    let html = `<h2 class="holo-titulo">${esc(titulo)}</h2>`;
    if (!estado.itens.length) {
      html += `<div class="holo-vazio">
        <svg viewBox="0 0 120 100" aria-hidden="true"><path d="M20 38L60 20L100 38L60 56Z"/><path d="M20 38V72L60 90V56M100 38V72L60 90"/><path d="M40 29L80 47V60"/></svg>
        <p>Conforme você escolhe, eu projeto o pedido aqui.</p></div>`;
    } else {
      html += `<ul class="holo-itens">` + estado.itens.map((i) =>
        `<li><span class="hi-nome">${i.quantidade}× ${esc(i.nome)}</span><span class="hi-linha"></span><span class="hi-preco">${brl(i.preco * i.quantidade)}</span></li>`).join("") + `</ul>`;
      html += `<dl class="holo-contas">
        <div><dt>Produtos</dt><dd>${brl(c.subtotal)}</dd></div>
        <div><dt>Frete${estado.uf ? " (" + estado.uf + ")" : ""}</dt><dd>${c.frete === null ? "informe o estado" : c.frete === 0 ? "grátis" : brl(c.frete)}</dd></div>
        <div class="holo-total"><dt>Total</dt><dd>${brl(c.total)}</dd></div>
        ${c.frete === null ? "" : `<div class="holo-pix"><dt>No Pix (5% off)</dt><dd>${brl(c.pix)}</dd></div>`}
      </dl>`;
      if (estado.confirmado) {
        html += `<div class="holo-carimbo"><strong>Pedido confirmado!</strong><span>Indo para o pagamento</span></div>`;
      } else if (estado.passo === "revisao") {
        html += `<button type="button" class="holo-confirmar" data-confirmar>Confirmar pedido</button>`;
      }
    }
    holos.forEach((h) => { h.innerHTML = html; });
    if (holoMovel) {
      holoMovel.innerHTML = html;
      holoMovel.hidden = !estado.itens.length;
    }
    document.querySelectorAll("[data-confirmar]").forEach((b) => b.addEventListener("click", () => {
      clienteDiz("Confirmar pedido");
      confirmar();
    }));
    const holo = $("holo");
    if (holo && !reduzido) {
      holo.classList.remove("piscou");
      void holo.offsetWidth;
      holo.classList.add("piscou");
    }
  }

  function esc(t) {
    const d = document.createElement("div");
    d.textContent = t;
    return d.innerHTML;
  }

  // ---------- esteira de atendimento ----------
  function saudar() {
    humor("ocioso");
    lumiDiz([
      "Oi! Eu sou a Lumi, da Nexo Eletrônicos. Vou iluminar o caminho do seu pedido, da bancada da oficina até a sua porta.",
      "Pra começar, como posso te chamar?",
    ]);
    estado.passo = "nome";
  }

  function menuPrincipal(texto) {
    estado.passo = "menu";
    const opts = dados.categorias.map((c) => ({ rotulo: c.nome, acao: () => escolherCategoria(c) }));
    opts.push({ rotulo: "Rastrear pedido", acao: rastrear });
    opts.push({ rotulo: "Tirar uma dúvida", acao: duvida });
    lumiDiz(texto, opts);
  }

  function escolherCategoria(c) {
    estado.passo = "produto";
    estado.categoria = c;
    humor("ocioso");
    const opts = c.produtos.slice(0, 6).map((p) => ({ rotulo: p.nome, produto: p, acao: () => escolherProduto(p) }));
    opts.push({ rotulo: "Outra categoria", acao: () => menuPrincipal("Sem problema! Qual seção da oficina você quer ver?") });
    lumiDiz(`Separei a seção ${c.nome} da bancada. Qual produto?`, opts);
  }

  function escolherProduto(p) {
    estado.passo = "quantidade";
    estado.produto = p;
    const jaTem = estado.itens.find((i) => i.id === p.id);
    const livre = p.estoque - (jaTem ? jaTem.quantidade : 0);
    if (livre <= 0) {
      lumiDiz(`Você já separou todas as unidades do ${p.nome} que temos. Quer ver outra coisa?`, depoisDeAdicionar());
      return;
    }
    const max = Math.min(3, livre);
    const opts = [];
    for (let q = 1; q <= max; q++) opts.push({ rotulo: q === 1 ? "1 unidade" : `${q} unidades`, acao: () => adicionar(p, q) });
    opts.push({ rotulo: "Voltar", acao: () => escolherCategoria(estado.categoria) });
    const aviso = livre <= 5 ? ` Só restam ${livre} na oficina.` : "";
    lumiDiz(`${p.nome} sai por ${brl(p.preco)}.${aviso} Quantas unidades?`, opts);
  }

  function depoisDeAdicionar() {
    return [
      { rotulo: "Escolher mais um produto", acao: () => menuPrincipal("Bora! Qual seção da oficina agora?") },
      { rotulo: "Revisar pedido", principal: true, acao: pedirUf },
    ];
  }

  function adicionar(p, q) {
    const ja = estado.itens.find((i) => i.id === p.id);
    if (ja) ja.quantidade += q; else estado.itens.push({ id: p.id, nome: p.nome, preco: p.preco, quantidade: q });
    estado.confirmado = false;
    humor("escrevendo");
    desenharHolo();
    setTimeout(() => humor("ocioso"), 900);
    lumiDiz("Projetei na tela! Quer levar mais alguma coisa?", depoisDeAdicionar());
    estado.passo = "mais";
  }

  function pedirUf() {
    if (!estado.itens.length) {
      menuPrincipal("A tela ainda está vazia. Escolhe uma seção da oficina pra começar?");
      return;
    }
    estado.passo = "uf";
    const opts = ["RJ", "SP", "MG", "ES"].map((uf) => ({ rotulo: uf, acao: () => definirUf(uf) }));
    opts.push({ rotulo: "Outro estado", acao: () => lumiDiz("Digita a sigla do seu estado, por exemplo BA ou PR.") });
    lumiDiz("Pra calcular o frete, me diz o seu estado.", opts);
  }

  function definirUf(uf) {
    estado.uf = uf;
    estado.passo = "revisao";
    desenharHolo();
    const c = contas();
    const frete = c.frete === 0 ? "O frete sai grátis." : `O frete para ${uf} fica ${brl(c.frete)}.`;
    lumiDiz(`${frete} Confere o pedido na tela? Se estiver tudo certo, é só confirmar.`, [
      { rotulo: "Confirmar pedido", principal: true, acao: confirmar },
      { rotulo: "Escolher mais um produto", acao: () => menuPrincipal("Claro! Qual seção da oficina?") },
      { rotulo: "Recomeçar o pedido", acao: recomecar },
    ]);
  }

  async function confirmar() {
    if (estado.passo !== "revisao" || estado.confirmado) return;
    humor("pensando");
    mostrarOpcoes([]);
    try {
      const r = await fetch(dados.urls.carrinho, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
        body: JSON.stringify({ itens: estado.itens.map((i) => ({ id: i.id, quantidade: i.quantidade })) }),
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.erro || "falha");
      estado.confirmado = true;
      estado.passo = "confirmado";
      humor("feliz");
      desenharHolo();
      const aviso = j.faltou && j.faltou.length ? ` Atenção: ${j.faltou.join(", ")} teve o estoque ajustado.` : "";
      lumiDiz([
        "Pedido confirmado! Agora é só informar o endereço de entrega e escolher o pagamento: Pix com 5% de desconto, cartão em até 10x sem juros ou boleto." + aviso,
        "A van da Nexo entrega em até 7 dias úteis depois do pagamento.",
      ], [{ rotulo: "Ir para o pagamento", href: j.checkout, principal: true }]);
      setTimeout(() => { window.location.href = j.checkout; }, reduzido ? 6000 : 4200);
    } catch (e) {
      humor("ocioso");
      estado.passo = "revisao";
      lumiDiz(`Deu um curto aqui: ${e.message === "falha" ? "não consegui falar com o caixa" : e.message} Quer tentar de novo?`, [
        { rotulo: "Tentar de novo", principal: true, acao: confirmar },
        { rotulo: "Recomeçar o pedido", acao: recomecar },
      ]);
    }
  }

  function recomecar() {
    estado.itens = [];
    estado.uf = "";
    estado.confirmado = false;
    desenharHolo();
    menuPrincipal("Tela limpa! Qual seção da oficina você quer ver?");
  }

  function rastrear() {
    lumiDiz("O rastreio fica no terminal ali da bancada: você coloca o código do pedido e o e-mail da compra, e eu acendo o caminho do pacote. Também posso consultar aqui se você me mandar o código (PED-XXXXXX).", [
      { rotulo: "Abrir área de rastreio", href: dados.urls.rastreio, principal: true },
      { rotulo: "Voltar às compras", acao: () => menuPrincipal("Beleza! Qual seção da oficina?") },
    ]);
  }

  function duvida() {
    estado.passo = "duvida";
    lumiDiz("Pode perguntar! Frete, pagamento, trocas, garantia ou qualquer produto.", [
      { rotulo: "Voltar às compras", acao: () => menuPrincipal("Beleza! Qual seção da oficina?") },
    ]);
  }

  async function perguntarApi(texto) {
    humor("pensando");
    $("status").lastChild.textContent = "digitando…";
    try {
      const r = await fetch(dados.urls.mensagem, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
        body: JSON.stringify({ mensagem: texto }),
      });
      const j = await r.json();
      humor("ocioso");
      const voltar = estado.itens.length && !estado.confirmado
        ? [{ rotulo: "Revisar pedido", principal: true, acao: pedirUf }, { rotulo: "Escolher mais um produto", acao: () => menuPrincipal("Qual seção da oficina?") }]
        : [{ rotulo: "Ver produtos", acao: () => menuPrincipal("Qual seção da oficina?") }];
      if (/PED-?[A-Z0-9]{6}/i.test(texto)) voltar.unshift({ rotulo: "Ver no rastreio", href: dados.urls.rastreio });
      lumiDiz(j.resposta || "Não entendi bem. Pode reformular?", voltar);
    } catch (e) {
      humor("ocioso");
      lumiDiz("Minha conexão piscou. Pode mandar de novo?");
    } finally {
      $("status").lastChild.textContent = "online na oficina";
    }
  }

  // ---------- texto livre ----------
  form.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const texto = campo.value.trim();
    if (!texto) return;
    campo.value = "";
    clienteDiz(texto);

    if (temPalavrao(texto)) {
      estado.pausado = true;
      humor("pausada");
      lumiDiz("Opa! Por aqui a gente conversa com respeito. Vou pausar o atendimento agora, tá? Quando quiser recomeçar, é só me chamar de boa.");
      return;
    }
    if (estado.pausado) {
      estado.pausado = false;
      humor("ocioso");
      if (estado.passo === "nome") { lumiDiz("Que bom te ver de volta! Como posso te chamar?"); return; }
      menuPrincipal("Que bom te ver de volta! Vamos continuar de onde paramos?");
      return;
    }

    if (estado.passo === "nome") {
      const nome = texto.replace(/^(meu nome (e|é)|me chamo|sou o|sou a|eu sou)\s+/i, "").split(/\s+/).slice(0, 2).join(" ").replace(/[^\p{L}\s'-]/gu, "");
      estado.nome = nome ? nome.charAt(0).toUpperCase() + nome.slice(1) : "";
      desenharHolo();
      menuPrincipal(estado.nome ? `Prazer, ${estado.nome}! O que você está procurando hoje?` : "Prazer! O que você está procurando hoje?");
      return;
    }
    if (estado.passo === "uf") {
      const uf = texto.toUpperCase().replace(/[^A-Z]/g, "").slice(0, 2);
      if (UFS.includes(uf)) { definirUf(uf); return; }
    }
    perguntarApi(texto);
  });

  // ---------- início ----------
  desenharHolo();
  saudar();
})();
