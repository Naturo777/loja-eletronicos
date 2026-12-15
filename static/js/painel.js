// Gráficos e interações do painel do administrador.
const Painel = (() => {
  const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
  const COR = {
    alta: css("--alta"), baixa: css("--baixa"), roxo: css("--cobre"), txt3: css("--txt3"),
    linha: css("--linha"), neutra: "#b8b6bf", preto: css("--preto"),
  };
  const brl = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
  const brlCurto = (v) => {
    const a = Math.abs(v), s = v < 0 ? "−" : "";
    if (a >= 1e6) return `${s}R$ ${(a / 1e6).toFixed(1).replace(".", ",")} mi`;
    if (a >= 1e3) return `${s}R$ ${(a / 1e3).toFixed(0)} mil`;
    return `${s}R$ ${a.toFixed(0)}`;
  };

  if (window.Chart) {
    Chart.defaults.font.family = '"Segoe UI", system-ui, sans-serif';
    Chart.defaults.font.size = 11;
    Chart.defaults.color = COR.txt3;
    Chart.defaults.plugins.legend.display = false;
    Chart.defaults.plugins.tooltip.backgroundColor = COR.preto;
    Chart.defaults.plugins.tooltip.padding = 10;
    Chart.defaults.plugins.tooltip.cornerRadius = 10;
    Chart.defaults.maintainAspectRatio = false;
  }
  const gradeY = { color: COR.linha, drawTicks: false };
  const semGrade = { display: false };

  // Abas acessíveis
  document.querySelectorAll("[role=tablist]").forEach((lista) => {
    const abas = [...lista.querySelectorAll("[role=tab]")];
    abas.forEach((aba) => aba.addEventListener("click", () => abas.forEach((a) => {
      a.setAttribute("aria-selected", a === aba);
      document.getElementById(a.getAttribute("aria-controls")).hidden = a !== aba;
    })));
  });

  // ---------- Contabilidade ----------
  function contabilidade(d) {
    const diario = new Chart(document.getElementById("g-diario"), {
      data: {
        labels: d.dias,
        datasets: [
          { type: "bar", label: "Resultado", data: d.lucro, order: 2, borderRadius: 4, maxBarThickness: 14,
            backgroundColor: d.lucro.map((v) => (v >= 0 ? COR.alta : COR.baixa)) },
          { type: "line", label: "Receita", data: d.receita, borderColor: COR.roxo, borderWidth: 2, pointRadius: 0, tension: .3, order: 1 },
          { type: "line", label: "Custos", data: d.custos, borderColor: COR.neutra, borderWidth: 2, borderDash: [5, 4], pointRadius: 0, tension: .3, order: 1 },
        ],
      },
      options: {
        interaction: { mode: "index", intersect: false },
        scales: { x: { grid: semGrade, ticks: { maxTicksLimit: innerWidth < 640 ? 5 : 8, maxRotation: 0 } }, y: { grid: gradeY, border: { display: false }, ticks: { callback: brlCurto } } },
        plugins: { tooltip: { callbacks: { label: (c) => ` ${c.dataset.label}: ${brl(c.parsed.y)}` } } },
      },
    });
    legendaPilulas("leg-diario", diario, [COR.alta, COR.roxo, COR.neutra]);

    new Chart(document.getElementById("g-mensal"), {
      type: "bar",
      data: { labels: d.meses, datasets: [{ label: "Resultado", data: d.lucro_mes, borderRadius: 6, maxBarThickness: 36,
        backgroundColor: d.lucro_mes.map((v) => (v >= 0 ? COR.alta : COR.baixa)) }] },
      options: {
        scales: { x: { grid: semGrade }, y: { grid: gradeY, border: { display: false }, ticks: { callback: brlCurto } } },
        plugins: { tooltip: { callbacks: { label: (c) => ` ${c.parsed.y >= 0 ? "Lucro" : "Déficit"}: ${brl(c.parsed.y)}` } } },
      },
    });

    const barrasH = (id, labels, valores, cor) => new Chart(document.getElementById(id), {
      type: "bar",
      data: { labels, datasets: [{ data: valores, backgroundColor: cor, borderRadius: 4, maxBarThickness: 16 }] },
      options: {
        indexAxis: "y",
        scales: { x: { grid: gradeY, border: { display: false }, ticks: { callback: brlCurto, maxTicksLimit: 5 } }, y: { grid: semGrade } },
        plugins: { tooltip: { callbacks: { label: (c) => ` ${brl(c.parsed.x)}` } } },
      },
    });
    barrasH("g-categorias", d.cat_nomes, d.cat_receita, COR.roxo);
    barrasH("g-despesas", d.desp_nomes, d.desp_valor, COR.neutra);
  }

  function legendaPilulas(id, chart, cores) {
    const alvo = document.getElementById(id);
    if (!alvo) return;
    chart.data.datasets.forEach((ds, i) => {
      const b = document.createElement("button");
      b.className = "pilula ativa";
      b.setAttribute("aria-pressed", "true");
      b.innerHTML = `<i style="width:9px;height:9px;border-radius:2px;background:${cores[i]}"></i>${ds.label}`;
      b.addEventListener("click", () => {
        const vis = !chart.isDatasetVisible(i);
        chart.setDatasetVisibility(i, vis);
        b.classList.toggle("ativa", vis); b.classList.toggle("desligada", !vis);
        b.setAttribute("aria-pressed", vis);
        chart.update();
      });
      alvo.appendChild(b);
    });
  }

  // ---------- Mercadoria: velas diárias do estoque ----------
  function mercadoria(url) {
    let velasChart, volumeChart, dados;
    const fmtData = (iso) => { const [a, m, d] = iso.split("-"); return `${d}/${m}`; };

    // Etiqueta com o último valor na borda direita (como a cotação atual no template)
    const etiquetas = {
      id: "etiquetas",
      afterDraw(chart) {
        const { ctx, chartArea, scales } = chart;
        const marcar = (valor, cor, texto) => {
          const y = scales.y.getPixelForValue(valor);
          if (y < chartArea.top || y > chartArea.bottom) return;
          ctx.save();
          ctx.font = "600 11px Segoe UI, sans-serif";
          const w = ctx.measureText(texto).width + 12;
          ctx.fillStyle = cor;
          ctx.beginPath(); ctx.roundRect(chartArea.right + 4, y - 9, w, 18, 5); ctx.fill();
          ctx.fillStyle = "#fff"; ctx.fillText(texto, chartArea.right + 10, y + 4);
          ctx.restore();
        };
        const v = dados.velas;
        if (chart.isDatasetVisible(3)) marcar(dados.minimo, COR.baixa, `mín ${dados.minimo}`);
        marcar(v[v.length - 1].c, COR.preto, `${v[v.length - 1].c} un.`);
      },
    };

    function mediaMovel(valores, n) {
      return valores.map((_, i) => (i < n - 1 ? null : +(valores.slice(i - n + 1, i + 1).reduce((a, b) => a + b, 0) / n).toFixed(1)));
    }

    function legenda(i) {
      const v = dados.velas[i];
      const mm = velasChart.data.datasets[2].data[i];
      document.getElementById("legenda-velas").innerHTML =
        `<span><i style="background:${v.c >= v.o ? COR.alta : COR.baixa}"></i><b>Estoque</b> ${fmtData(v.data)} · ${v.c} un.</span>` +
        `<span><i style="background:${COR.roxo}"></i><b>Média 7d</b> ${mm ?? "—"}</span>` +
        `<span><i style="background:${COR.baixa}"></i><b>Mínimo</b> ${dados.minimo}</span>`;
      document.getElementById("ohlc").innerHTML =
        `<span>A <b>${v.o}</b></span><span>M <b>${v.h}</b></span><span>m <b>${v.l}</b></span><span>F <b>${v.c}</b></span>` +
        `<span class="${v.entradas ? "alta" : "neutro"}">+${v.entradas}</span><span class="${v.saidas ? "baixa" : "neutro"}">−${v.saidas}</span>`;
    }

    function desenhar() {
      const v = dados.velas;
      const labels = v.map((x) => fmtData(x.data));
      const cor = v.map((x) => (x.c > x.o ? COR.alta : x.c < x.o ? COR.baixa : COR.neutra));
      const corpo = v.map((x) => (x.o === x.c ? [x.o - 0.25, x.c + 0.25] : [Math.min(x.o, x.c), Math.max(x.o, x.c)]));
      const mm = mediaMovel(v.map((x) => x.c), 7);
      const max = Math.max(...v.map((x) => x.h), dados.minimo) * 1.12;

      velasChart?.destroy(); volumeChart?.destroy();
      velasChart = new Chart(document.getElementById("g-velas"), {
        data: {
          labels,
          datasets: [
            { type: "bar", label: "Máx/mín", data: v.map((x) => [x.l, x.h]), backgroundColor: cor, barPercentage: .12, categoryPercentage: 1, grouped: false, order: 3 },
            { type: "bar", label: "Abertura/fechamento", data: corpo, backgroundColor: cor, barPercentage: .7, categoryPercentage: 1, grouped: false, borderRadius: 1, order: 2 },
            { type: "line", label: "Média 7d", data: mm, borderColor: COR.roxo, borderWidth: 1.5, borderDash: [2, 3], pointRadius: 0, tension: .35, order: 1, spanGaps: true },
            { type: "line", label: "Mínimo", data: v.map(() => dados.minimo), borderColor: COR.baixa, borderWidth: 1, borderDash: [6, 4], pointRadius: 0, order: 1 },
          ],
        },
        options: {
          layout: { padding: { right: 64 } },
          interaction: { mode: "index", intersect: false },
          onHover: (_, el) => { if (el.length) legenda(el[0].index); },
          scales: {
            x: { grid: { color: COR.linha }, ticks: { maxTicksLimit: innerWidth < 640 ? 4 : 8, maxRotation: 0 } },
            y: { position: "right", min: 0, suggestedMax: max, grid: { color: COR.linha }, border: { display: false }, ticks: { maxTicksLimit: 6 } },
          },
          plugins: {
            tooltip: {
              filter: (c) => c.datasetIndex === 1,
              callbacks: {
                title: (c) => `Dia ${c[0].label}`,
                label: (c) => { const x = v[c.dataIndex]; return [` Abertura ${x.o} · Fechamento ${x.c}`, ` Máxima ${x.h} · Mínima ${x.l}`, ` Entradas +${x.entradas} · Vendas −${x.saidas}`]; },
              },
            },
          },
        },
        plugins: [etiquetas],
      });
      document.getElementById("g-velas").addEventListener("mouseleave", () => legenda(v.length - 1));

      volumeChart = new Chart(document.getElementById("g-volume"), {
        type: "bar",
        data: { labels, datasets: [{ label: "Vendidas", data: v.map((x) => x.saidas), borderRadius: 2,
          backgroundColor: v.map((x) => (x.entradas ? COR.alta : "#d4d3d9")), barPercentage: .7, categoryPercentage: 1 }] },
        options: {
          layout: { padding: { right: 64 } },
          scales: { x: { display: false }, y: { position: "right", grid: semGrade, border: { display: false }, ticks: { maxTicksLimit: 3 } } },
          plugins: { tooltip: { callbacks: { title: (c) => `Dia ${c[0].label}`, label: (c) => ` ${c.parsed.y} un. vendidas${v[c.dataIndex].entradas ? ` · reposição +${v[c.dataIndex].entradas}` : ""}` } } },
        },
      });

      const repos = v.filter((x) => x.entradas);
      const vendidas = v.reduce((s, x) => s + x.saidas, 0);
      document.getElementById("eventos").innerHTML =
        `<span>${fmtData(v[0].data)}</span><span>${repos.length} reposiç${repos.length === 1 ? "ão" : "ões"} · ${vendidas} un. vendidas no período</span><span>${fmtData(v[v.length - 1].data)}</span>`;
      document.querySelectorAll("[data-serie]").forEach((b) => {
        const idx = b.dataset.serie === "media" ? 2 : 3;
        const vis = b.getAttribute("aria-pressed") === "true";
        velasChart.setDatasetVisibility(idx, vis);
      });
      velasChart.update();
      legenda(v.length - 1);
    }

    async function carregar(dias) {
      const r = await fetch(`${url}?dias=${dias}`, { headers: { Accept: "application/json" } });
      dados = await r.json();
      desenhar();
    }

    document.querySelectorAll("[data-dias]").forEach((a) => a.addEventListener("click", (e) => {
      e.preventDefault();
      document.querySelectorAll("[data-dias]").forEach((x) => x.classList.toggle("ativo", x === a));
      carregar(a.dataset.dias);
    }));
    document.querySelectorAll("[data-serie]").forEach((b) => b.addEventListener("click", () => {
      const vis = b.getAttribute("aria-pressed") !== "true";
      b.setAttribute("aria-pressed", vis);
      b.classList.toggle("ativa", vis); b.classList.toggle("desligada", !vis);
      velasChart.setDatasetVisibility(b.dataset.serie === "media" ? 2 : 3, vis);
      velasChart.update();
    }));
    carregar(90);
  }

  return { contabilidade, mercadoria };
})();
