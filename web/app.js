(() => {
  const STORAGE_TEMA = "cv_analisador_tema";
  const STORAGE_HIST = "cv_analisador_historico_v1";

  let exemplos = {};
  let modoCv = "arquivo";
  let arquivoSelecionado = null;
  let resultadoAtual = null;

  const $ = (id) => document.getElementById(id);

  function escaparHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function faixaNota(nota) {
    if (nota >= 75) return "Alta compatibilidade";
    if (nota >= 50) return "Compatibilidade média";
    return "Baixa compatibilidade";
  }

  function destacarTermos(texto, encontradas, ausentes = []) {
    let seguro = escaparHtml(texto || "");
    const mapa = {};
    const termos = [
      ...(encontradas || []).map((t) => [t.trim(), "kw-match"]),
      ...(ausentes || []).map((t) => [t.trim(), "kw-missing"]),
    ]
      .filter(([t]) => t.length >= 2)
      .sort((a, b) => b[0].length - a[0].length);

    termos.forEach(([termo, cls], idx) => {
      const esc = escaparHtml(termo).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const re = new RegExp(`(?<![\\w/])(${esc})(?![\\w/])`, "gi");
      seguro = seguro.replace(re, (m) => {
        const token = `__KW_${idx}_${Object.keys(mapa).length}__`;
        mapa[token] = `<span class="${cls}">${m}</span>`;
        return token;
      });
    });

    Object.entries(mapa).forEach(([token, htmlChip]) => {
      seguro = seguro.split(token).join(htmlChip);
    });
    return seguro.replace(/\n/g, "<br/>");
  }

  function aplicarTema(escuro) {
    document.documentElement.setAttribute("data-theme", escuro ? "dark" : "light");
    $("btnTema").textContent = escuro ? "Modo claro" : "Modo escuro";
    localStorage.setItem(STORAGE_TEMA, escuro ? "dark" : "light");
  }

  function atualizarStatus() {
    const cvOk = modoCv === "arquivo" ? Boolean(arquivoSelecionado) : $("inputCvTexto").value.trim().length >= 50;
    const vagaOk = $("inputVagaTexto").value.trim().length >= 30;
    $("statusCv").textContent = cvOk ? "● Currículo pronto" : "● Aguardando currículo";
    $("statusCv").className = `status-pill ${cvOk ? "ok" : "wait"}`;
    $("statusVaga").textContent = vagaOk ? "● Vaga pronta" : "● Aguardando descrição da vaga";
    $("statusVaga").className = `status-pill ${vagaOk ? "ok" : "wait"}`;
  }

  function setModoCv(novoModo) {
    modoCv = novoModo;
    const isArq = novoModo === "arquivo";
    $("tabArquivo").classList.toggle("active", isArq);
    $("tabTexto").classList.toggle("active", !isArq);
    $("painelArquivo").classList.toggle("hidden", !isArq);
    $("painelTexto").classList.toggle("hidden", isArq);
    atualizarStatus();
  }

  function mostrarErro(msg) {
    const box = $("alertaErro");
    if (!msg) {
      box.classList.add("hidden");
      box.textContent = "";
      return;
    }
    box.textContent = msg;
    box.classList.remove("hidden");
  }

  function mostrarLgpd(ocultados) {
    const box = $("alertaLgpd");
    if (!ocultados || ocultados.length === 0) {
      box.classList.add("hidden");
      return;
    }
    box.textContent = `Para sua privacidade, ocultamos automaticamente seus dados de contato (${ocultados.join(", ")}) durante a análise.`;
    box.classList.remove("hidden");
  }

  function idiomaSelecionado() {
    const checked = document.querySelector('input[name="idioma"]:checked');
    return checked ? checked.value : "pt";
  }

  function renderizarResultado(r, ocultados = []) {
    resultadoAtual = r;
    mostrarLgpd(ocultados);
    $("secaoResultado").classList.remove("hidden");

    const nota = Number(r.nota_compatibilidade || 0);
    $("notaValor").textContent = String(nota);
    $("ringProgress").setAttribute("stroke-dasharray", `${nota}, 100`);
    $("notaFaixa").textContent = faixaNota(nota);
    $("notaContagem").textContent = `${r.palavras_chave_encontradas.length} competências encontradas · ${r.palavras_chave_ausentes.length} ausentes`;
    $("resumoGeral").textContent = r.resumo || "";

    const criterios = r.criterios
      ? [
          ["Requisitos obrigatórios (50%)", r.criterios.requisitos_obrigatorios],
          ["Requisitos desejáveis (20%)", r.criterios.requisitos_desejaveis],
          ["Senioridade e experiência (20%)", r.criterios.senioridade],
          ["Estrutura e leitura ATS (10%)", r.criterios.estrutura_ats],
        ]
      : [["Compatibilidade geral", nota]];

    $("criteriosBarras").innerHTML = criterios
      .map(
        ([nome, valor]) => `
        <div>
          <div class="criteria-row-head"><span>${escaparHtml(nome)}</span><strong>${valor}%</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width:${valor}%"></div></div>
        </div>`
      )
      .join("");

    const vagaTexto = $("inputVagaTexto").value.trim();
    $("vagaDestacada").innerHTML = destacarTermos(vagaTexto, r.palavras_chave_encontradas, r.palavras_chave_ausentes);
    $("resumoDestacado").innerHTML = destacarTermos(r.resumo_profissional_sugerido, r.palavras_chave_encontradas);

    $("countAusentes").textContent = String(r.palavras_chave_ausentes.length);
    $("chipsAusentes").innerHTML = r.palavras_chave_ausentes
      .map((k) => `<span class="kw-missing">+ ${escaparHtml(k)}</span>`)
      .join("");

    $("countEncontradas").textContent = String(r.palavras_chave_encontradas.length);
    $("chipsEncontradas").innerHTML = r.palavras_chave_encontradas
      .map((k) => `<span class="kw-match">${escaparHtml(k)}</span>`)
      .join("");

    $("listaFortes").innerHTML = (r.pontos_fortes || []).map((i) => `<li>${escaparHtml(i)}</li>`).join("");
    $("listaLacunas").innerHTML = (r.lacunas || []).map((i) => `<li>${escaparHtml(i)}</li>`).join("");

    const melhorias = r.melhorias || [];
    $("countMelhorias").textContent = String(melhorias.length);
    $("listaMelhorias").innerHTML = melhorias
      .map(
        (m, idx) => `
        <div class="melhoria-item">
          <div class="melhoria-orig"><strong>${idx + 1}. Como está hoje:</strong> "${escaparHtml(m.trecho_original)}"</div>
          <div class="melhoria-sug">Sugestão: ${destacarTermos(m.sugestao, [...r.palavras_chave_encontradas, ...r.palavras_chave_ausentes])}</div>
          <div class="melhoria-motivo">Por que ajuda: ${escaparHtml(m.motivo)}</div>
          <button class="btn btn-ghost btn-sm btn-copiar-melhoria" data-idx="${idx}" type="button">Copiar sugestão</button>
        </div>`
      )
      .join("");

    document.querySelectorAll(".btn-copiar-melhoria").forEach((btn) => {
      btn.addEventListener("click", () => copiarTexto(melhorias[Number(btn.dataset.idx)].sugestao, btn));
    });

    $("textoResumoSugerido").textContent = r.resumo_profissional_sugerido || "";
    $("textoMensagemRecrutador").textContent =
      r.mensagem_recrutador ||
      `Olá! Me candidatei à vaga e gostaria de destacar minha experiência com ${(r.palavras_chave_encontradas || []).slice(0, 4).join(", ")}. Fico à disposição para conversarmos!`;

    $("secaoResultado").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function copiarTexto(texto, btn) {
    try {
      await navigator.clipboard.writeText(texto);
      const original = btn.textContent;
      btn.textContent = "Copiado!";
      setTimeout(() => { btn.textContent = original; }, 1400);
    } catch {
      btn.textContent = "Falha ao copiar";
    }
  }

  function carregarHistorico() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_HIST) || "[]");
    } catch {
      return [];
    }
  }

  function salvarNoHistorico(resultado, rotulo) {
    const lista = carregarHistorico();
    lista.unshift({
      id: Date.now(),
      data: new Date().toLocaleString("pt-BR"),
      rotulo: (rotulo || "Sem rótulo").slice(0, 60),
      nota: resultado.nota_compatibilidade,
      encontradas: resultado.palavras_chave_encontradas.length,
      ausentes: resultado.palavras_chave_ausentes.length,
      resultado,
    });
    localStorage.setItem(STORAGE_HIST, JSON.stringify(lista.slice(0, 20)));
    renderizarHistorico();
  }

  function renderizarHistorico() {
    const lista = carregarHistorico();
    $("countHistorico").textContent = String(lista.length);
    const cont = $("historicoConteudo");
    if (lista.length === 0) {
      cont.innerHTML = `<p class="muted">Nenhuma análise salva ainda.</p>`;
      return;
    }
    const deltaHtml =
      lista.length >= 2
        ? `<p style="margin:0 0 10px; font-weight:700;">Última análise: ${lista[0].nota}/100 (${lista[0].nota - lista[1].nota >= 0 ? "+" : ""}${lista[0].nota - lista[1].nota} pts vs. anterior)</p>`
        : "";
    cont.innerHTML =
      deltaHtml +
      `<table class="data-table">
        <thead><tr><th>Data</th><th>Vaga</th><th>Nota</th><th>Ação</th></tr></thead>
        <tbody>
          ${lista
            .map(
              (item, idx) => `
            <tr>
              <td>${escaparHtml(item.data)}</td>
              <td>${escaparHtml(item.rotulo)}</td>
              <td><strong>${item.nota}/100</strong></td>
              <td><button class="btn btn-ghost btn-sm btn-abrir-hist" data-idx="${idx}" type="button">Abrir</button></td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
      <div style="margin-top:10px;"><button id="btnLimparHist" class="btn btn-ghost btn-sm" type="button">Apagar histórico</button></div>`;

    cont.querySelectorAll(".btn-abrir-hist").forEach((btn) => {
      btn.addEventListener("click", () => renderizarResultado(lista[Number(btn.dataset.idx)].resultado, []));
    });
    $("btnLimparHist").addEventListener("click", () => {
      localStorage.removeItem(STORAGE_HIST);
      renderizarHistorico();
    });
  }

  async function carregarExemplos() {
    try {
      const resp = await fetch("/api/v1/exemplos");
      exemplos = await resp.json();
      const sel = $("selectExemplo");
      sel.innerHTML = Object.keys(exemplos)
        .map((area) => `<option value="${escaparHtml(area)}">${escaparHtml(area)}</option>`)
        .join("");
    } catch {
      $("selectExemplo").innerHTML = `<option value="">Indisponível</option>`;
    }
  }

  async function executarAnalise() {
    mostrarErro("");
    const vaga = $("inputVagaTexto").value.trim();
    const apiKey = $("inputApiKey").value.trim();
    const lgpd = $("chkLgpd").checked;
    const idioma = idiomaSelecionado();

    if (modoCv === "texto") {
      const cvTexto = $("inputCvTexto").value.trim();
      const exemploMatch = Object.values(exemplos).find(
        (ex) => ex.cv.trim() === cvTexto && ex.vaga.trim() === vaga
      );
      if (!apiKey && exemploMatch) {
        renderizarResultado(exemploMatch.resultado, []);
        return;
      }
    }

    $("loadingBox").classList.remove("hidden");
    $("btnAnalisar").disabled = true;

    try {
      const headers = {};
      if (apiKey) headers["X-Gemini-Key"] = apiKey;

      let resp;
      if (modoCv === "arquivo") {
        if (!arquivoSelecionado) {
          throw new Error("Selecione um arquivo PDF, DOCX ou TXT (ou mude para 'Colar texto').");
        }
        const form = new FormData();
        form.append("arquivo", arquivoSelecionado);
        form.append("vaga", vaga);
        form.append("idioma", idioma);
        form.append("ocultar_dados_pessoais", String(lgpd));
        resp = await fetch("/api/v1/analisar/arquivo", { method: "POST", headers, body: form });
      } else {
        headers["Content-Type"] = "application/json";
        resp = await fetch("/api/v1/analisar", {
          method: "POST",
          headers,
          body: JSON.stringify({
            curriculo: $("inputCvTexto").value,
            vaga,
            idioma,
            ocultar_dados_pessoais: lgpd,
          }),
        });
      }

      const dados = await resp.json();
      if (!resp.ok) {
        const detalhe = Array.isArray(dados.detail)
          ? dados.detail.map((d) => d.msg).join("; ")
          : dados.detail || "Não foi possível concluir a análise.";
        throw new Error(detalhe);
      }
      renderizarResultado(dados.resultado, dados.dados_ocultados || []);
      const rotulo = (vaga.split("\n")[0] || "Análise").trim();
      salvarNoHistorico(dados.resultado, rotulo);
    } catch (err) {
      mostrarErro(err.message || "Erro inesperado ao analisar.");
    } finally {
      $("loadingBox").classList.add("hidden");
      $("btnAnalisar").disabled = false;
    }
  }

  async function importarVagaPorLink() {
    const erro = $("erroUrl");
    erro.classList.add("hidden");
    const url = $("inputVagaUrl").value.trim();
    if (!url) return;
    $("btnImportarUrl").disabled = true;
    try {
      const resp = await fetch("/api/v1/vaga-url", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const dados = await resp.json();
      if (!resp.ok) throw new Error(dados.detail || "Erro ao importar link.");
      $("inputVagaTexto").value = dados.texto;
      atualizarStatus();
    } catch (err) {
      erro.textContent = err.message;
      erro.classList.remove("hidden");
    } finally {
      $("btnImportarUrl").disabled = false;
    }
  }

  async function exportarArquivo(formato) {
    if (!resultadoAtual) return;
    const resp = await fetch(`/api/v1/exportar/${formato}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(resultadoAtual),
    });
    if (!resp.ok) {
      mostrarErro("Não foi possível exportar o relatório.");
      return;
    }
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = formato === "pdf" ? "analise-curriculo.pdf" : "analise-curriculo.md";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function executarRanking() {
    const erro = $("erroRanking");
    erro.classList.add("hidden");
    const cv = $("inputCvTexto").value.trim();
    if (cv.length < 50) {
      erro.textContent = "Para o ranking paralelo, cole o texto do currículo na aba 'Colar texto' (mín. 50 caracteres).";
      erro.classList.remove("hidden");
      return;
    }
    const vagas = {};
    ["rankVaga1", "rankVaga2", "rankVaga3"].forEach((id, i) => {
      const t = $(id).value.trim();
      if (t) vagas[`${i + 1}. ${(t.split("\n")[0] || "Vaga").slice(0, 45)}`] = t;
    });
    if (Object.keys(vagas).length < 2) {
      erro.textContent = "Preencha pelo menos 2 vagas para gerar o ranking.";
      erro.classList.remove("hidden");
      return;
    }
    $("btnRanking").disabled = true;
    $("btnRanking").textContent = "Analisando em paralelo...";
    try {
      const headers = { "Content-Type": "application/json" };
      const apiKey = $("inputApiKey").value.trim();
      if (apiKey) headers["X-Gemini-Key"] = apiKey;
      const resp = await fetch("/api/v1/ranking", {
        method: "POST",
        headers,
        body: JSON.stringify({
          curriculo: cv,
          vagas,
          idioma: idiomaSelecionado(),
          ocultar_dados_pessoais: $("chkLgpd").checked,
        }),
      });
      const dados = await resp.json();
      if (!resp.ok) throw new Error(dados.detail || "Falha ao gerar ranking.");
      $("resultadoRanking").innerHTML = `
        <table class="data-table">
          <thead><tr><th>Vaga</th><th>Nota</th><th>Termos ausentes / status</th></tr></thead>
          <tbody>
            ${dados.itens
              .map(
                (i) => `
              <tr>
                <td>${escaparHtml(i.rotulo)}</td>
                <td><strong>${i.resultado ? `${i.resultado.nota_compatibilidade}/100` : "—"}</strong></td>
                <td>${escaparHtml(i.resultado ? i.resultado.palavras_chave_ausentes.slice(0, 5).join(", ") : i.erro)}</td>
              </tr>`
              )
              .join("")}
          </tbody>
        </table>`;
      $("resultadoRanking").classList.remove("hidden");
    } catch (err) {
      erro.textContent = err.message;
      erro.classList.remove("hidden");
    } finally {
      $("btnRanking").disabled = false;
      $("btnRanking").textContent = "Gerar ranking";
    }
  }

  // Inicialização de eventos
  aplicarTema(localStorage.getItem(STORAGE_TEMA) === "dark");
  $("btnTema").addEventListener("click", () => {
    aplicarTema(document.documentElement.getAttribute("data-theme") !== "dark");
  });

  $("tabArquivo").addEventListener("click", () => setModoCv("arquivo"));
  $("tabTexto").addEventListener("click", () => setModoCv("texto"));

  const dz = $("painelArquivo");
  const fileInput = $("inputArquivo");
  function selecionarArquivo(file) {
    if (!file) return;
    arquivoSelecionado = file;
    $("dropzoneTitulo").textContent = `Arquivo selecionado: ${file.name}`;
    $("dropzoneSub").textContent = `${(file.size / 1024).toFixed(1)} KB · pronto para análise`;
    atualizarStatus();
  }
  dz.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => selecionarArquivo(fileInput.files[0]));
  dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("dragover"); });
  dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
  dz.addEventListener("drop", (e) => {
    e.preventDefault();
    dz.classList.remove("dragover");
    selecionarArquivo(e.dataTransfer.files[0]);
  });

  $("inputCvTexto").addEventListener("input", atualizarStatus);
  $("inputVagaTexto").addEventListener("input", atualizarStatus);

  $("btnCarregarExemplo").addEventListener("click", () => {
    const area = $("selectExemplo").value;
    const dados = exemplos[area];
    if (!dados) return;
    setModoCv("texto");
    $("inputCvTexto").value = dados.cv;
    $("inputVagaTexto").value = dados.vaga;
    atualizarStatus();
    mostrarErro("");
    renderizarResultado(dados.resultado, []);
  });

  $("btnLimpar").addEventListener("click", () => {
    arquivoSelecionado = null;
    fileInput.value = "";
    $("dropzoneTitulo").textContent = "Clique ou arraste seu currículo aqui";
    $("dropzoneSub").textContent = "PDF, DOCX ou TXT até 5 MB (máx. 15 páginas)";
    $("inputCvTexto").value = "";
    $("inputVagaTexto").value = "";
    $("secaoResultado").classList.add("hidden");
    resultadoAtual = null;
    mostrarErro("");
    mostrarLgpd([]);
    atualizarStatus();
  });

  $("btnAnalisar").addEventListener("click", executarAnalise);
  $("btnImportarUrl").addEventListener("click", importarVagaPorLink);
  $("btnBaixarPdf").addEventListener("click", () => exportarArquivo("pdf"));
  $("btnBaixarMd").addEventListener("click", () => exportarArquivo("markdown"));
  $("btnCopiarResumo").addEventListener("click", () => copiarTexto($("textoResumoSugerido").textContent, $("btnCopiarResumo")));
  $("btnCopiarMensagem").addEventListener("click", () => copiarTexto($("textoMensagemRecrutador").textContent, $("btnCopiarMensagem")));
  $("btnRanking").addEventListener("click", executarRanking);

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.add("hidden"));
      btn.classList.add("active");
      $(`tab-${btn.dataset.tab}`).classList.remove("hidden");
    });
  });

  document.querySelectorAll(".chk-revisao").forEach((chk) => {
    chk.addEventListener("change", () => {
      const total = document.querySelectorAll(".chk-revisao").length;
      const marcados = document.querySelectorAll(".chk-revisao:checked").length;
      $("checklistBarra").style.width = `${(marcados / total) * 100}%`;
      $("checklistTexto").textContent =
        marcados === total
          ? "Currículo revisado! Tudo pronto para enviar na candidatura."
          : `Progresso da revisão: ${marcados} de ${total} etapas concluídas.`;
    });
  });

  carregarExemplos();
  renderizarHistorico();
  atualizarStatus();
})();
