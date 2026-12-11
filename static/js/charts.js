/* Gráfico evolutivo (peso e % de gordura) cruzado com as metas ativas, via Chart.js */
(function () {
  "use strict";

  var dadosEl = document.getElementById("dados-grafico");
  var canvas = document.getElementById("grafico-evolucao");
  if (!dadosEl || !canvas || typeof Chart === "undefined") return;

  var dados = JSON.parse(dadosEl.textContent || "{}");
  var pontos = dados.pontos || [];
  var metas = dados.metas || [];
  var botoes = document.querySelectorAll("[data-filtro-periodicidade]");
  var grafico = null;

  function filtrar(periodicidade) {
    return periodicidade === "todos"
      ? pontos
      : pontos.filter(function (p) { return p.periodicidade === periodicidade; });
  }

  function linhaMeta(meta, rotulosLen) {
    return {
      label: "Meta: " + meta.titulo + " (" + meta.valor_alvo + (meta.tipo === "gordura" ? "%" : " kg") + ")",
      data: Array(rotulosLen).fill(meta.valor_alvo),
      borderColor: meta.tipo === "gordura" ? "#d97706" : "#6b21a8",
      borderDash: [6, 6],
      borderWidth: 2,
      pointRadius: 0,
      fill: false,
      yAxisID: meta.tipo === "gordura" ? "yGordura" : "yPeso",
    };
  }

  function desenhar(periodicidade) {
    var serie = filtrar(periodicidade);
    var rotulos = serie.map(function (p) { return p.label.split("-").reverse().join("/"); });

    var datasets = [
      {
        label: "Peso (kg)",
        data: serie.map(function (p) { return p.peso; }),
        borderColor: "#0f5132",
        backgroundColor: "rgba(15,81,50,0.12)",
        tension: 0.35,
        fill: true,
        yAxisID: "yPeso",
      },
      {
        label: "% Gordura",
        data: serie.map(function (p) { return p.gordura; }),
        borderColor: "#20c997",
        backgroundColor: "rgba(32,201,151,0.12)",
        tension: 0.35,
        fill: false,
        yAxisID: "yGordura",
      },
    ];
    metas.forEach(function (m) { datasets.push(linhaMeta(m, rotulos.length)); });

    if (grafico) grafico.destroy();
    grafico = new Chart(canvas, {
      type: "line",
      data: { labels: rotulos, datasets: datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: { legend: { position: "bottom" } },
        scales: {
          yPeso: { type: "linear", position: "left", title: { display: true, text: "Peso (kg)" } },
          yGordura: { type: "linear", position: "right", grid: { drawOnChartArea: false }, title: { display: true, text: "% Gordura" } },
        },
      },
    });
  }

  botoes.forEach(function (botao) {
    botao.addEventListener("click", function () {
      botoes.forEach(function (b) { b.classList.remove("ativo"); });
      botao.classList.add("ativo");
      desenhar(botao.getAttribute("data-filtro-periodicidade"));
    });
  });

  desenhar("todos");
})();
