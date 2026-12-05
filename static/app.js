"use strict";
const $ = (s, r = document) => r.querySelector(s);
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const view = () => $("#view");

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  if (res.status === 401 && path !== "/api/login" && path !== "/api/me") showLogin();
  if (!res.ok) {
    let msg = res.status + " " + res.statusText;
    try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || j); } catch (_) {}
    throw new Error(msg);
  }
  return res.json();
}

function toast(msg) {
  const t = document.createElement("div");
  t.className = "toast"; t.textContent = msg;
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2600);
}

const S = { user: null, usuarios: [], vocab: null, status: null, demo: null, draft: null, editId: null, result: null, prev: null, diff: null, minuta: "", review: null, isDemo: false };

/* ---------- helpers ---------- */
function docsFor(area) { const d = S.vocab.documentos || {}; return [...(d[area] || []), ...(d.Geral || [])]; }
function fatosFor(area) { const f = S.vocab.fatos || {}; return [...(f[area] || []), ...(f.Geral || [])]; }
function docName(k) { for (const l of Object.values(S.vocab.documentos || {})) { const x = l.find((d) => d.chave === k); if (x) return x.nome; } return k; }
function fatoDesc(k) { for (const l of Object.values(S.vocab.fatos || {})) { const x = l.find((d) => d.chave === k); if (x) return x.descricao; } return k; }
function fmtDate(d) { if (!d) return "—"; const m = String(d).match(/^(\d{4})-(\d{2})-(\d{2})/); return m ? `${m[3]}/${m[2]}/${m[1]}` : d; }
function fmtDateTime(d) { try { return new Date(d).toLocaleString("pt-BR"); } catch (_) { return d; } }
function situacaoTag(s) { const cls = s === "Concluído" || s === "Arquivado" ? "green" : s === "Em andamento" ? "amber" : "purple"; return `<span class="tag ${cls}">${esc(s)}</span>`; }
function resultadoTag(r) {
  if (!r) return `<span class="tag">Sem resultado</span>`;
  const cls = { "Favorável": "green", "Parcialmente favorável": "green", "Desfavorável": "red", "Acordo": "purple", "Indeterminado": "" }[r] ?? "";
  return `<span class="tag ${cls}">${esc(r)}</span>`;
}
function srcChip(f) {
  const tipo = f.tipo || (String(f.id).startsWith("ORI") ? "orientacao" : "caso");
  const label = f.rotulo || (tipo === "orientacao" ? "Orientação " : "Caso ") + f.id;
  const icon = tipo === "caso"
    ? `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2.5"/></svg>`
    : `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m4 16-.8 4.8L8 20l11-11-4-4zM13.5 6.5l4 4"/></svg>`;
  return `<button class="src ${tipo === "caso" ? "caso" : ""}" data-src-tipo="${esc(tipo)}" data-src-id="${esc(f.id)}" title="Abrir fonte">${icon} ${esc(label)}</button>`;
}
function respTags(list) { return (list || []).length ? list.map((u) => `<span class="tag">${esc(u.nome)}</span>`).join(" ") : `<span class="meta">Sem responsável</span>`; }
function selectOpts(list, sel, empty) { return (empty !== undefined ? `<option value="">${esc(empty)}</option>` : "") + list.map((o) => `<option ${o === sel ? "selected" : ""}>${esc(o)}</option>`).join(""); }
function emptyDraft(area) {
  const a = area || S.vocab.areas[0];
  return { area: a, tipo_demanda: (S.vocab.tipos[a] || [])[0] || "", resumo_fatos: "", questao_juridica: "", fatos: [], docs: {}, encaminhamento: "", situacao: "Em triagem", resultado: "", responsaveis: S.user ? [S.user.id] : [] };
}
function draftToDemanda(d) {
  return {
    area: d.area, tipo_demanda: d.tipo_demanda, resumo_fatos: d.resumo_fatos, questao_juridica: d.questao_juridica, fatos: [...d.fatos],
    documentos_apresentados: Object.keys(d.docs).filter((k) => d.docs[k] === "a"),
    documentos_pendentes: Object.keys(d.docs).filter((k) => d.docs[k] === "p"),
  };
}
function demandaToDraft(dm, extra = {}) {
  const docs = {};
  (dm.documentos_apresentados || []).forEach((k) => (docs[k] = "a"));
  (dm.documentos_pendentes || []).forEach((k) => (docs[k] = "p"));
  return { ...emptyDraft(dm.area), ...dm, fatos: [...(dm.fatos || [])], docs, ...extra };
}

/* ---------- router ---------- */
const routes = { inicio: viewInicio, nova: viewNova, historico: viewHistorico, caso: viewCaso, indicadores: viewIndicadores, orientacoes: viewOrientacoes, orientacao: viewOrientacaoPage };
async function router() {
  if (!S.user) return;
  const h = location.hash.replace(/^#\/?/, "") || "inicio";
  const [pathPart, query] = h.split("?");
  const [name, arg] = pathPart.split("/");
  const params = new URLSearchParams(query || "");
  document.querySelectorAll("#nav a").forEach((a) => a.classList.toggle("active", a.dataset.route === (name === "caso" ? "historico" : name === "orientacao" ? "orientacoes" : name)));
  $("#sidebar").classList.remove("open");
  const fn = routes[name] || viewInicio;
  view().innerHTML = `<p class="empty">Carregando…</p>`;
  try { await fn(arg ? decodeURIComponent(arg) : null, params); } catch (e) { view().innerHTML = `<div class="alert danger"><strong>Erro ao carregar</strong>${esc(e.message)}</div>`; }
  window.scrollTo(0, 0);
}

/* ---------- Início ---------- */
async function viewInicio() {
  const p = await api("/api/painel");
  const areas = Object.entries(p.por_area || {});
  const max = Math.max(1, ...areas.map(([, n]) => n));
  view().innerHTML = `
    <div class="page-header"><div class="page-heading"><h1>Central de conhecimento do DJ</h1><p class="sub">Casos anteriores, orientações internas e triagem de novas demandas em um só lugar. Dados atualizados em ${fmtDate(p.data_dos_dados)} (sintéticos).</p></div>
    <a class="btn" href="#/nova"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>Nova demanda</a></div>
    <div class="grid g4 stats-grid">
      <div class="card stat p"><div class="n">${p.total_casos}</div><div class="l">Casos cadastrados</div></div>
      <div class="card stat a"><div class="n">${p.em_analise}</div><div class="l">Em triagem / análise</div></div>
      <div class="card stat k"><div class="n">${p.em_andamento}</div><div class="l">Em andamento</div></div>
      <div class="card stat g"><div class="n">${p.concluidos}</div><div class="l">Concluídos</div></div>
    </div>
    <div class="grid g2" style="margin-top:16px">
      <div class="card"><h2>Demandas recentes</h2>
        <table class="resp"><thead><tr><th>Caso</th><th>Área / tipo</th><th>Responsáveis</th><th>Situação</th><th>Registro</th></tr></thead><tbody>
        ${(p.recentes || []).map((c) => `<tr class="click" data-go="#/caso/${esc(c.id)}"><td><strong>${esc(c.id)}</strong></td><td>${esc(c.area)} · ${esc(c.tipo_demanda)}</td><td>${respTags(c.responsaveis)}</td><td>${situacaoTag(c.situacao)}</td><td>${fmtDate(c.data_registro)}</td></tr>`).join("")}
        </tbody></table>
      </div>
      <div class="card"><h2>Casos por área</h2>
        ${areas.map(([a, n]) => `<div style="margin:10px 0"><div class="row"><span>${esc(a)}</span><span class="spacer"></span><strong>${n}</strong></div><div class="bar"><span style="width:${(n / max) * 100}%;background:var(--purple)"></span></div></div>`).join("")}
        <div class="alert ok" style="margin-top:16px"><strong>Como usar</strong>Cadastre a nova demanda: o sistema busca casos semelhantes, aponta documentos pendentes e próximos passos, sempre com a fonte. A equipe revisa tudo antes de qualquer decisão.</div>
      </div>
    </div>`;
}

/* ---------- Nova demanda ---------- */
async function viewNova(_, params) {
  const casoId = params.get("caso");
  if (casoId && S.editId !== casoId) {
    const c = await api(`/api/casos/${encodeURIComponent(casoId)}`);
    const docs = {}; (c.documentos || []).forEach((d) => (docs[d.chave] = d.status === "apresentado" ? "a" : "p"));
    S.draft = { area: c.area, tipo_demanda: c.tipo_demanda, resumo_fatos: c.resumo_fatos, questao_juridica: c.questao_juridica || "", fatos: (c.fatos || []).map((f) => f.chave).filter((k) => k && k !== "livre"), docs, encaminhamento: c.encaminhamento || "", situacao: c.situacao, resultado: c.resultado || "", responsaveis: (c.responsaveis || []).map((u) => u.id) };
    S.editId = casoId; S.result = S.prev = S.diff = S.review = null; S.isDemo = false;
  } else if (!casoId && S.editId) { S.editId = null; S.draft = null; S.result = S.prev = S.diff = S.review = null; }
  if (!S.draft) S.draft = emptyDraft();
  view().innerHTML = `
    <div class="row"><div><h1>${S.editId ? "Caso " + esc(S.editId) : "Nova demanda"}</h1><p class="sub">${S.editId ? "Edite o registro e refaça a busca de contexto. O próprio caso é excluído da comparação." : "Registre a demanda da triagem. A busca considera área, tipo, fatos, documentos e termos do resumo."}</p></div>
    <span class="spacer"></span>${S.editId ? "" : `<button class="btn ghost" id="btn-demo">▶ Carregar exemplo de demonstração</button><button class="btn ghost" id="btn-limpar">Limpar</button>`}</div>
    <div class="split">
      <div><div class="card" id="form-card"></div></div>
      <div id="result-col"></div>
    </div>`;
  renderForm(); renderResults();
  $("#btn-demo")?.addEventListener("click", loadDemo);
  $("#btn-limpar")?.addEventListener("click", () => { S.draft = emptyDraft(); S.result = S.prev = S.diff = S.review = null; S.isDemo = false; S.minuta = ""; renderForm(); renderResults(); });
}

async function loadDemo() {
  if (!S.demo) S.demo = await api("/api/demo");
  S.draft = demandaToDraft(S.demo.demanda, { situacao: "Em triagem", resultado: "", encaminhamento: "" });
  S.minuta = S.demo.minuta || ""; S.isDemo = true; S.result = S.prev = S.diff = S.review = null;
  renderForm(); renderResults(); toast("Exemplo fictício carregado");
  await runAnalysis();
}

function renderForm() {
  const d = S.draft, v = S.vocab;
  const tipos = v.tipos[d.area] || [];
  const fatos = fatosFor(d.area), docs = docsFor(d.area);
  $("#form-card").innerHTML = `
    <h2>Dados da triagem</h2>
    <div class="grid g2">
      <div><label for="f-area">Área</label><select id="f-area">${selectOpts(v.areas, d.area)}</select></div>
      <div><label for="f-tipo">Tipo de demanda</label><select id="f-tipo">${selectOpts(tipos, d.tipo_demanda)}</select></div>
    </div>
    <label for="f-resumo">Resumo dos fatos</label>
    <textarea id="f-resumo" placeholder="Descreva os fatos relatados (use apenas dados fictícios)">${esc(d.resumo_fatos)}</textarea>
    <label for="f-questao">Questão jurídica identificada</label>
    <input type="text" id="f-questao" value="${esc(d.questao_juridica)}">
    <label>Fatos relevantes</label>
    <div class="checks">${fatos.map((f) => `<label class="check"><input type="checkbox" data-fato="${esc(f.chave)}" ${d.fatos.includes(f.chave) ? "checked" : ""}> <span>${esc(f.descricao)}</span></label>`).join("") || `<span class="empty">Sem fatos catalogados.</span>`}</div>
    <label>Documentos <span class="hint">(apresentado · pendente · não informado)</span></label>
    <div>${docs.map((doc) => { const st = d.docs[doc.chave] || "n"; return `<div class="docrow"><span>${esc(doc.nome)}</span><span class="seg" data-doc="${esc(doc.chave)}">
      <button type="button" data-st="a" class="${st === "a" ? "on-a" : ""}">Apresentado</button><button type="button" data-st="p" class="${st === "p" ? "on-p" : ""}">Pendente</button><button type="button" data-st="n" class="${st === "n" ? "on-n" : ""}">—</button></span></div>`; }).join("")}</div>
    <label for="f-enc">Encaminhamento</label>
    <input type="text" id="f-enc" value="${esc(d.encaminhamento)}" placeholder="Ex.: Notificação extrajudicial; Ajuizamento; Orientação">
    <div class="grid g2">
      <div><label for="f-sit">Situação</label><select id="f-sit">${selectOpts(v.situacoes, d.situacao)}</select></div>
      <div><label for="f-res">Resultado (quando houver)</label><select id="f-res">${selectOpts(v.resultados.filter(Boolean), d.resultado, "Sem resultado")}</select></div>
    </div>
    <label>Estagiários(as) responsáveis</label>
    <div class="checks">${S.usuarios.map((u) => `<label class="check"><input type="checkbox" data-resp="${esc(u.id)}" ${(d.responsaveis || []).includes(u.id) ? "checked" : ""}> <span>${esc(u.nome)}</span></label>`).join("")}</div>
    <div class="row" style="margin-top:18px">
      <button class="btn" id="btn-analisar"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>${S.status?.modo === "ia" ? "Consultar a base e a IA" : "Buscar contexto e orientação"}</button>
      <button class="btn green" id="btn-salvar">${S.editId ? "Salvar alterações" : "Salvar caso"}</button>
    </div>
    <p class="hint">A busca não salva o caso. Salvar inclui o registro no histórico (fonte: cadastro no ELEVEN BRAIN, sintético).</p>`;
  $("#f-area").onchange = (e) => { const a = e.target.value; const keepF = fatosFor(a).map((f) => f.chave), keepD = docsFor(a).map((x) => x.chave);
    S.draft = { ...d, area: a, tipo_demanda: (v.tipos[a] || [])[0] || "", fatos: d.fatos.filter((k) => keepF.includes(k)), docs: Object.fromEntries(Object.entries(d.docs).filter(([k]) => keepD.includes(k))) }; renderForm(); };
  $("#f-tipo").onchange = (e) => (d.tipo_demanda = e.target.value);
  $("#f-resumo").oninput = (e) => (d.resumo_fatos = e.target.value);
  $("#f-questao").oninput = (e) => (d.questao_juridica = e.target.value);
  $("#f-enc").oninput = (e) => (d.encaminhamento = e.target.value);
  $("#f-sit").onchange = (e) => (d.situacao = e.target.value);
  $("#f-res").onchange = (e) => (d.resultado = e.target.value);
  document.querySelectorAll("[data-fato]").forEach((cb) => (cb.onchange = () => { const k = cb.dataset.fato; d.fatos = cb.checked ? [...new Set([...d.fatos, k])] : d.fatos.filter((x) => x !== k); }));
  document.querySelectorAll("[data-resp]").forEach((cb) => (cb.onchange = () => { const k = cb.dataset.resp, cur = d.responsaveis || []; d.responsaveis = cb.checked ? [...new Set([...cur, k])] : cur.filter((x) => x !== k); }));
  document.querySelectorAll(".seg[data-doc]").forEach((seg) => seg.querySelectorAll("button").forEach((b) => (b.onclick = () => {
    const k = seg.dataset.doc, st = b.dataset.st; if (st === "n") delete d.docs[k]; else d.docs[k] = st;
    seg.querySelectorAll("button").forEach((x) => (x.className = x.dataset.st === (d.docs[k] || "n") ? "on-" + x.dataset.st : ""));
  })));
  $("#btn-analisar").onclick = runAnalysis;
  $("#btn-salvar").onclick = saveCase;
}

async function saveCase() {
  const d = S.draft;
  if (!d.resumo_fatos.trim()) return toast("Preencha o resumo dos fatos");
  const dm = draftToDemanda(d);
  const body = { ...dm, encaminhamento: d.encaminhamento, situacao: d.situacao, resultado: d.resultado || null, responsaveis: d.responsaveis || [] };
  const btn = $("#btn-salvar"); btn.disabled = true;
  try {
    const c = S.editId ? await api(`/api/casos/${encodeURIComponent(S.editId)}`, { method: "PUT", body }) : await api("/api/casos", { method: "POST", body });
    toast(`Caso ${c.id} salvo no histórico`);
    if (!S.editId) { S.editId = c.id; history.replaceState(null, "", `#/nova?caso=${encodeURIComponent(c.id)}`); $("h1").textContent = "Caso " + c.id; $("#btn-salvar").textContent = "Salvar alterações"; }
  } catch (e) { toast("Erro ao salvar: " + e.message); } finally { btn.disabled = false; }
}

async function runAnalysis() {
  const d = S.draft;
  if (!d.resumo_fatos.trim() && !d.fatos.length) return toast("Informe ao menos o resumo ou fatos");
  const btn = $("#btn-analisar");
  const label = S.status?.modo === "ia" ? "Consultando a base e a IA… (pode levar até 30 s)" : "Consultando a base…";
  if (btn) { btn.disabled = true; btn.innerHTML = `<span class="spinner"></span> ${label}`; }
  try {
    const r = await api("/api/orientacao", { method: "POST", body: { demanda: draftToDemanda(d), excluir_caso_id: S.editId } });
    S.prev = S.result; S.result = r; S.diff = S.prev ? computeDiff(S.prev, r) : null; S.review = null;
    renderResults();
    if (window.innerWidth < 1100) $("#result-col").scrollIntoView({ behavior: "smooth" });
  } catch (e) { toast("Erro na busca: " + e.message); }
  finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg>${S.status?.modo === "ia" ? "Consultar a base e a IA" : "Buscar contexto e orientação"}`;
    }
  }
}

function computeDiff(a, b) {
  const ids = (r) => new Set(r.contexto.casos_semelhantes.map((c) => c.caso.id));
  const al = (r) => new Map(r.contexto.alertas.map((x) => [x.tipo, x]));
  const ori = (r) => new Set(r.contexto.orientacoes.map((o) => o.id));
  const its = (r) => new Set([...r.documentos_a_solicitar, ...r.informacoes_a_confirmar, ...r.proximos_passos].map((i) => i.texto));
  const sub = (x, y) => [...x].filter((k) => !(y instanceof Map ? y.has(k) : y.has(k)));
  const A = { c: ids(a), al: al(a), o: ori(a), i: its(a) }, B = { c: ids(b), al: al(b), o: ori(b), i: its(b) };
  return {
    casosMais: sub(B.c, A.c), casosMenos: sub(A.c, B.c),
    alertasMais: sub(B.al.keys(), A.al).map((k) => B.al.get(k)), alertasMenos: sub(A.al.keys(), B.al).map((k) => A.al.get(k)),
    oriMais: sub(B.o, A.o), oriMenos: sub(A.o, B.o), itensMais: sub(B.i, A.i), itensMenos: sub(A.i, B.i),
  };
}

const ALERT_TITLES = { amostra_pequena: "Amostra pequena", conflito_resultados: "Conflito entre resultados", registro_inconsistente: "Registro inconsistente", informacao_insuficiente: "Informação insuficiente", sem_orientacao: "Sem orientação específica" };

function renderResults() {
  const col = $("#result-col"); if (!col) return;
  const r = S.result;
  if (!r) { col.innerHTML = `<div class="card"><h2>Contexto e orientação</h2><p class="empty">Preencha a demanda e clique em “Buscar contexto e orientação”, ou carregue o exemplo de demonstração.</p></div>`; return; }
  const ctx = r.contexto;
  const concl = ctx.casos_semelhantes.filter((c) => c.grupo === "concluido"), and = ctx.casos_semelhantes.filter((c) => c.grupo !== "concluido");
  const est = ctx.estatistica_comparavel || {};
  const modo = r.modo === "ia" ? `<span class="tag green">IA ao vivo · ${esc(r.modelo || "")}</span>` : `<span class="tag amber">Modo demonstração — regras determinísticas, sem modelo de IA</span>`;
  const df = S.diff;
  const diffHtml = df ? `<div class="diff"><strong>O que mudou desde a busca anterior</strong>
      ${!(df.casosMais.length || df.casosMenos.length || df.alertasMais.length || df.alertasMenos.length || df.oriMais.length || df.oriMenos.length || df.itensMais.length || df.itensMenos.length) ? `<div>Nenhuma mudança nos casos, alertas ou sugestões.</div>` : ""}
      ${df.casosMais.length ? `<div class="plus">+ Casos recuperados: ${df.casosMais.map(esc).join(", ")}</div>` : ""}
      ${df.casosMenos.length ? `<div class="minus">− Casos que saíram: ${df.casosMenos.map(esc).join(", ")}</div>` : ""}
      ${df.alertasMais.map((a) => `<div class="plus">+ Alerta: ${esc(ALERT_TITLES[a.tipo] || a.tipo)}</div>`).join("")}
      ${df.alertasMenos.map((a) => `<div class="minus">− Alerta resolvido: ${esc(ALERT_TITLES[a.tipo] || a.tipo)}</div>`).join("")}
      ${df.oriMais.length ? `<div class="plus">+ Orientações aplicáveis: ${df.oriMais.map(esc).join(", ")}</div>` : ""}
      ${df.oriMenos.length ? `<div class="minus">− Orientações: ${df.oriMenos.map(esc).join(", ")}</div>` : ""}
      ${df.itensMais.length ? `<div class="plus">+ ${df.itensMais.length} sugestão(ões) nova(s)</div>` : ""}
      ${df.itensMenos.length ? `<div class="minus">− ${df.itensMenos.length} sugestão(ões) removida(s): ${df.itensMenos.slice(0, 3).map(esc).join(" · ")}${df.itensMenos.length > 3 ? "…" : ""}</div>` : ""}
    </div>` : "";
  const demoBtns = S.isDemo && S.demo?.alteracoes?.length ? `<div class="card" style="border-color:var(--purple)"><h3>Demonstração: altere um dado e refaça a busca</h3><div class="row">${S.demo.alteracoes.map((a, i) => `<button class="btn ghost small" data-alt="${i}">${esc(a.rotulo)}</button>`).join("")}</div></div>` : "";
  const itemList = (arr) => arr.length ? `<ul class="items">${arr.map((i) => `<li>${esc(i.texto)} ${i.confianca === "parcial" ? `<span class="tag amber">conferir</span>` : ""}<div>${(i.fontes || []).map(srcChip).join("")}</div></li>`).join("")}</ul>` : `<p class="empty">Nenhum item sustentado pelas fontes recuperadas.</p>`;
  const caseCard = (c) => `<div class="case ${c.grupo === "concluido" ? "concl" : "and"}">
      <div class="case-head"><span class="case-id" data-src-tipo="caso" data-src-id="${esc(c.caso.id)}">${esc(c.caso.id)}</span>${situacaoTag(c.caso.situacao)}${c.grupo === "concluido" ? resultadoTag(c.caso.resultado) : ""}<span class="spacer"></span><span class="meta">${esc(c.caso.tipo_demanda)} · ${fmtDate(c.caso.data_registro)}</span></div>
      <div>${esc(c.caso.resumo_fatos)}</div>
      <div class="meta" style="margin-top:4px"><strong>Encaminhamento:</strong> ${esc(c.caso.encaminhamento || "—")}</div>
      <div class="meta"><strong>Fonte:</strong> ${esc(c.fonte || c.caso.fonte)}</div>
      <div class="meta" style="margin-top:6px"><strong>Por que foi recuperado:</strong></div>
      <ul class="motivos">${c.motivos.map((m) => `<li>${esc(m)}</li>`).join("")}</ul>
      ${(c.inconsistencias || []).length ? `<div class="alert danger" style="margin-top:8px"><strong>Inconsistência no registro</strong>${c.inconsistencias.map(esc).join("<br>")}</div>` : ""}
    </div>`;
  col.innerHTML = `
    ${demoBtns}
    <div class="card">
      <div class="row"><h2 style="margin:0">Contexto recuperado</h2><span class="spacer"></span>${modo}</div>
      <p class="meta">Consulta em ${fmtDateTime(ctx.consulta_em)} · ${ctx.casos_semelhantes.length} caso(s) semelhante(s) · ${ctx.orientacoes.length} orientação(ões) vigente(s)${r.falha_ia ? ` · <span style="color:var(--red)">IA indisponível, usando regras: ${esc(r.falha_ia)}</span>` : ""}</p>
      ${diffHtml}
      ${ctx.alertas.length ? ctx.alertas.map((a) => `<div class="alert ${a.tipo === "conflito_resultados" || a.tipo === "registro_inconsistente" ? "danger" : "warn"}"><strong>${esc(ALERT_TITLES[a.tipo] || a.tipo)}</strong>${esc(a.mensagem)}${(a.casos || []).length ? `<div>${a.casos.map((id) => srcChip({ tipo: "caso", id })).join("")}</div>` : ""}</div>`).join("") : `<div class="alert ok"><strong>Sem alertas</strong>Os registros recuperados não apresentam conflito ou lacuna relevante. A revisão da equipe continua necessária.</div>`}
      ${ctx.requer_revisao_humana ? `<div class="alert danger"><strong>Revisão humana recomendada</strong>Os dados recuperados não permitem uma conclusão segura. Encaminhe para análise de advogado(a) supervisor(a).</div>` : ""}
      <div class="meta">Casos diretamente comparáveis com resultado: <strong>${est.concluidos_com_resultado ?? 0}</strong> (favorável ${est.favoravel ?? 0} · parcial ${est.parcialmente_favoravel ?? 0} · desfavorável ${est.desfavoravel ?? 0} · acordo ${est.acordo ?? 0}). ${est.amostra_suficiente ? "" : "Amostra insuficiente para qualquer percentual."} Isto é descritivo e não indica chance de êxito.</div>
    </div>
    <div class="card">
      <h2>Casos semelhantes</h2>
      <div class="section-title"><span class="tag green">Concluídos</span><span class="meta">${concl.length}</span></div>
      ${concl.map(caseCard).join("") || `<p class="empty">Nenhum caso concluído semelhante.</p>`}
      <div class="section-title"><span class="tag amber">Em andamento</span><span class="meta">${and.length}</span></div>
      ${and.map(caseCard).join("") || `<p class="empty">Nenhum caso em andamento semelhante.</p>`}
      <div class="section-title">Orientações internas aplicadas</div>
      ${ctx.orientacoes.map((o) => `<div class="row" style="margin-bottom:6px">${srcChip({ tipo: "orientacao", id: o.id, rotulo: o.id + " — " + o.titulo })}<span class="meta">v${esc(o.versao)} · vigente desde ${fmtDate(o.vigente_desde)} · ${esc(o.motivo || "")}</span></div>`).join("") || `<p class="empty">Nenhuma.</p>`}
    </div>
    <div class="card">
      <div class="row"><h2 style="margin:0">Orientação para triagem</h2><span class="spacer"></span><span class="tag purple">Itens para revisão da equipe</span></div>
      <h3 style="margin-top:14px">Documentos a solicitar</h3>${itemList(r.documentos_a_solicitar)}
      <h3 style="margin-top:14px">Informações a confirmar</h3>${itemList(r.informacoes_a_confirmar)}
      <h3 style="margin-top:14px">Próximos passos sugeridos</h3>${itemList(r.proximos_passos)}
      ${r.observacoes?.length ? `<h3 style="margin-top:14px">Observações</h3>${itemList(r.observacoes)}` : ""}
      <p class="hint" style="margin-top:12px">${esc(r.aviso)}</p>
    </div>
    <div class="card" id="minuta-card">
      <h2>Revisão de minuta de petição inicial</h2>
      <p class="meta">Cole uma minuta fictícia. O sistema aponta lacunas, inconsistências com a triagem e itens para conferência — não reescreve nem autoriza protocolo.</p>
      <textarea id="minuta" style="min-height:160px" placeholder="Cole aqui a minuta fictícia…">${esc(S.minuta)}</textarea>
      <div class="row" style="margin-top:10px"><button class="btn" id="btn-minuta">Revisar minuta</button></div>
      <div id="review"></div>
    </div>`;
  col.querySelectorAll("[data-alt]").forEach((b) => (b.onclick = () => applyAlteration(S.demo.alteracoes[+b.dataset.alt])));
  $("#minuta").oninput = (e) => (S.minuta = e.target.value);
  $("#btn-minuta").onclick = runReview;
  renderReview();
}

function applyAlteration(a) {
  const d = S.draft;
  if (a.adicionar_fato && !d.fatos.includes(a.adicionar_fato)) d.fatos.push(a.adicionar_fato);
  if (a.remover_fato) d.fatos = d.fatos.filter((k) => k !== a.remover_fato);
  if (a.mover_documento_para_apresentados) d.docs[a.mover_documento_para_apresentados] = "a";
  if (a.mover_documento_para_pendentes) d.docs[a.mover_documento_para_pendentes] = "p";
  renderForm(); toast("Alteração aplicada: " + a.rotulo); runAnalysis();
}

async function runReview() {
  if (!S.minuta.trim()) return toast("Cole uma minuta fictícia");
  const btn = $("#btn-minuta");
  const label = S.status?.modo === "ia" ? "Revisando com IA… (pode levar até 20 s)" : "Revisando…";
  btn.disabled = true; btn.innerHTML = `<span class="spinner"></span> ${label}`;
  try { S.review = await api("/api/revisar-minuta", { method: "POST", body: { demanda: draftToDemanda(S.draft), minuta: S.minuta, excluir_caso_id: S.editId } }); renderReview(); }
  catch (e) { toast("Erro na revisão: " + e.message); } finally { btn.disabled = false; btn.textContent = "Revisar minuta"; }
}
function renderReview() {
  const box = $("#review"); if (!box || !S.review) return;
  const r = S.review, cat = { lacuna: ["Lacuna", "amber"], inconsistencia: ["Inconsistência", "red"], conferir: ["Conferir", "purple"] };
  box.innerHTML = `<div class="row" style="margin-top:14px"><h3 style="margin:0">Apontamentos (${r.apontamentos.length})</h3><span class="spacer"></span>${r.modo === "ia" ? `<span class="tag green">IA ao vivo · ${esc(r.modelo || "")}</span>` : `<span class="tag amber">Modo demonstração — regras</span>`}</div>
    ${r.falha_ia ? `<p class="meta" style="color:var(--red)">IA indisponível, usando regras: ${esc(r.falha_ia)}</p>` : ""}
    <ul class="items">${r.apontamentos.map((a) => { const [l, c] = cat[a.categoria] || [a.categoria, ""]; return `<li><span class="tag ${c}">${esc(l)}</span> ${esc(a.texto)}${a.trecho ? `<div class="meta" style="margin-top:4px">Trecho: “${esc(a.trecho)}”</div>` : ""}<div>${(a.fontes || []).map(srcChip).join("")}</div></li>`; }).join("") || `<li class="empty">Nenhum apontamento.</li>`}</ul>
    <p class="hint">${esc(r.aviso)}</p>`;
}

/* ---------- Histórico ---------- */
const H = { q: "", area: "", tipo: "", situacao: "", resultado: "", responsavel: "" };
async function viewHistorico() {
  const v = S.vocab;
  const allTipos = [...new Set(Object.values(v.tipos).flat())];
  view().innerHTML = `<h1>Histórico de casos</h1><p class="sub">Registros sintéticos simulando o export do Law Office, mais os casos cadastrados aqui.</p>
    <div class="card"><div class="grid g4">
      <div style="grid-column:1/-1"><input type="search" id="h-q" placeholder="Buscar por texto, ID, documento ou fato…" value="${esc(H.q)}"></div>
      <div><select id="h-area">${selectOpts(v.areas, H.area, "Todas as áreas")}</select></div>
      <div><select id="h-tipo">${selectOpts(H.area ? v.tipos[H.area] || [] : allTipos, H.tipo, "Todos os tipos")}</select></div>
      <div><select id="h-sit">${selectOpts(v.situacoes, H.situacao, "Todas as situações")}</select></div>
      <div><select id="h-res"><option value="">Todos os resultados</option>${v.resultados.filter(Boolean).map((x) => `<option ${x === H.resultado ? "selected" : ""}>${esc(x)}</option>`).join("")}<option value="sem_resultado" ${H.resultado === "sem_resultado" ? "selected" : ""}>Sem resultado</option></select></div>
      <div><select id="h-resp"><option value="">Todos os responsáveis</option>${S.usuarios.map((u) => `<option value="${esc(u.id)}" ${u.id === H.responsavel ? "selected" : ""}>${esc(u.nome)}</option>`).join("")}<option value="sem_responsavel" ${H.responsavel === "sem_responsavel" ? "selected" : ""}>Sem responsável</option></select></div>
    </div></div>
    <div class="card" id="h-list"><p class="empty">Carregando…</p></div>`;
  let timer;
  const load = async () => {
    const qs = new URLSearchParams(Object.entries(H).filter(([, x]) => x));
    const r = await api("/api/casos?" + qs);
    $("#h-list").innerHTML = `<div class="meta" style="margin-bottom:8px">${r.total} caso(s)</div><table class="resp"><thead><tr><th>Caso</th><th>Área / tipo</th><th>Resumo</th><th>Responsáveis</th><th>Situação</th><th>Resultado</th><th>Registro</th></tr></thead><tbody>
      ${r.casos.map((c) => `<tr class="click" data-go="#/caso/${esc(c.id)}"><td><strong>${esc(c.id)}</strong></td><td>${esc(c.area)}<div class="meta">${esc(c.tipo_demanda)}</div></td><td>${esc((c.resumo_fatos || "").slice(0, 140))}${(c.resumo_fatos || "").length > 140 ? "…" : ""}</td><td>${respTags(c.responsaveis)}</td><td>${situacaoTag(c.situacao)}</td><td>${resultadoTag(c.resultado)}</td><td>${fmtDate(c.data_registro)}</td></tr>`).join("") || `<tr><td colspan="7" class="empty">Nenhum caso encontrado.</td></tr>`}</tbody></table>`;
  };
  $("#h-q").oninput = (e) => { H.q = e.target.value; clearTimeout(timer); timer = setTimeout(load, 250); };
  $("#h-area").onchange = (e) => { H.area = e.target.value; H.tipo = ""; viewHistorico(); };
  $("#h-tipo").onchange = (e) => { H.tipo = e.target.value; load(); };
  $("#h-sit").onchange = (e) => { H.situacao = e.target.value; load(); };
  $("#h-res").onchange = (e) => { H.resultado = e.target.value; load(); };
  $("#h-resp").onchange = (e) => { H.responsavel = e.target.value; load(); };
  await load();
}

/* ---------- Caso (página e gaveta) ---------- */
function casoHtml(c, full) {
  const ap = (c.documentos || []).filter((d) => d.status === "apresentado"), pe = (c.documentos || []).filter((d) => d.status !== "apresentado");
  return `
    <div class="row" style="margin-bottom:8px">${situacaoTag(c.situacao)}${resultadoTag(c.resultado)}<span class="tag">${c.sintetico ? "Dado sintético" : ""}</span></div>
    <dl class="kv">
      <dt>Área</dt><dd>${esc(c.area)}</dd><dt>Tipo de demanda</dt><dd>${esc(c.tipo_demanda)}</dd>
      <dt>Questão jurídica</dt><dd>${esc(c.questao_juridica || "—")}</dd><dt>Encaminhamento</dt><dd>${esc(c.encaminhamento || "—")}</dd>
      <dt>Responsáveis</dt><dd>${respTags(c.responsaveis)}</dd>
      <dt>Fonte</dt><dd>${esc(c.fonte)}</dd><dt>Registro</dt><dd>${fmtDate(c.data_registro)} · ${esc(c.responsavel || "—")}</dd>
    </dl>
    <h3 style="margin-top:14px">Resumo dos fatos</h3><p>${esc(c.resumo_fatos)}</p>
    <h3>Fatos</h3><ul>${(c.fatos || []).map((f) => `<li>${esc(f.descricao)} ${f.chave && f.chave !== "livre" ? `<span class="meta">(${esc(f.chave)})</span>` : ""}</li>`).join("") || "<li class='empty'>—</li>"}</ul>
    <div class="grid g2"><div><h3>Documentos apresentados</h3><ul>${ap.map((d) => `<li>${esc(d.nome)}</li>`).join("") || "<li class='empty'>—</li>"}</ul></div>
    <div><h3>Documentos pendentes</h3><ul>${pe.map((d) => `<li>${esc(d.nome)}</li>`).join("") || "<li class='empty'>—</li>"}</ul></div></div>
    <h3>Orientações aplicáveis</h3><div>${(c.orientacoes_aplicaveis || []).map((o) => srcChip({ tipo: "orientacao", id: o.id, rotulo: o.id + " — " + o.titulo })).join("") || "<span class='empty'>—</span>"}</div>
    ${(c.minutas || []).length ? `<h3 style="margin-top:14px">Minutas</h3>${c.minutas.map((m) => `<div class="pre">${esc(m.texto)}</div><div class="meta">${fmtDate(m.criado_em)}</div>`).join("")}` : ""}
    ${full ? `<details class="relations-details"><summary>Relações no grafo de conhecimento (${(c.relacoes || []).length})</summary><table><thead><tr><th>Origem</th><th>Relação</th><th>Destino</th></tr></thead><tbody>${(c.relacoes || []).map((r) => `<tr><td>${esc(r.origem_tipo)} ${esc(r.origem_id)}</td><td>${esc(r.relacao)}</td><td>${r.destino_tipo === "caso" ? srcChip({ tipo: "caso", id: r.destino_id }) : esc(r.destino_tipo + " " + r.destino_id)}</td></tr>`).join("")}</tbody></table></details>` : `<p style="margin-top:14px"><a href="#/caso/${esc(c.id)}">Abrir página completa do caso, com relações</a></p>`}`;
}
async function viewCaso(id) {
  const c = await api(`/api/casos/${encodeURIComponent(id)}`);
  const atuais = (c.responsaveis || []).map((u) => u.id);
  view().innerHTML = `<div class="row"><div><h1>${esc(c.id)}</h1><p class="sub">${esc(c.area)} · ${esc(c.tipo_demanda)}</p></div><span class="spacer"></span>
    <a class="btn ghost" href="#/historico">← Histórico</a><a class="btn" href="#/nova?caso=${encodeURIComponent(c.id)}">Editar e refazer busca</a></div>
    <div class="card">${casoHtml(c, true)}</div>
    <div class="card"><h2>Estagiários(as) responsáveis</h2>
      <div class="checks">${S.usuarios.map((u) => `<label class="check"><input type="checkbox" data-caso-resp="${esc(u.id)}" ${atuais.includes(u.id) ? "checked" : ""}> <span>${esc(u.nome)}</span></label>`).join("")}</div>
      <div class="row" style="margin-top:12px"><button class="btn green small" id="btn-resp">Salvar responsáveis</button></div>
    </div>
    <div class="card" id="juiz-card"></div>`;
  $("#btn-resp").onclick = async () => {
    const responsaveis = [...document.querySelectorAll("[data-caso-resp]:checked")].map((x) => x.dataset.casoResp);
    try { await api(`/api/casos/${encodeURIComponent(c.id)}/responsaveis`, { method: "PUT", body: { responsaveis } }); toast("Responsáveis atualizados"); viewCaso(c.id); }
    catch (e) { toast("Erro ao salvar: " + e.message); }
  };
  if (J.caso !== c.id) Object.assign(J, { caso: c.id, historico: [], msgs: [], feitas: 0, max: 6, encerrada: false, busy: false, modo: null, falha: null, aviso: "" });
  renderJuiz();
}

/* ---------- Simulador de Juiz ---------- */
const J = { caso: null, historico: [], msgs: [], feitas: 0, max: 6, encerrada: false, busy: false, modo: null, falha: null, aviso: "" };
function juizMsgHtml(m) {
  if (m.papel === "estagiario") return `<div class="msg est"><div class="who">Você</div>${esc(m.texto)}</div>`;
  return `<div class="msg juiz"><div class="who">Juiz(a) simulado(a)</div>
    ${m.comentario_resposta ? `<p>${esc(m.comentario_resposta)}</p>` : ""}
    ${m.pergunta ? `<p><strong>${esc(m.pergunta)}</strong></p>` : ""}
    ${m.motivacao ? `<p class="meta">Por que esta pergunta: ${esc(m.motivacao)}</p>` : ""}
    ${m.informacao_insuficiente ? `<p class="meta">O registro do caso não traz informação suficiente sobre este ponto; confirme com a equipe.</p>` : ""}
    ${(m.referencias || []).length ? `<div class="meta">Elementos do caso: ${m.referencias.map((r) => esc(r.codigo + " — " + r.rotulo)).join(" · ")}</div>` : ""}
    <div>${(m.fontes || []).map(srcChip).join("")}</div></div>`;
}
function renderJuiz() {
  const el = $("#juiz-card"); if (!el) return;
  const started = J.msgs.length > 0;
  el.innerHTML = `<div class="row"><h2>Simulador de Juiz</h2><span class="spacer"></span>${started ? `<span class="tag purple">Pergunta ${Math.min(J.feitas, J.max)} de ${J.max}</span>` : ""}${J.modo ? `<span class="tag">${J.modo === "ia" ? "IA ao vivo" : "Modo demonstração"}</span>` : ""}</div>
    <div class="alert warn"><strong>Treino</strong>${esc(J.aviso || "Simulação educacional: o Simulador de Juiz não é juiz, não prevê decisões e não substitui a avaliação de advogado(a) ou supervisor(a).")} A conversa não é salva.</div>
    ${J.falha ? `<p class="meta ai-warning">IA indisponível, usando regras: ${esc(J.falha)}</p>` : ""}
    <div class="chat">${J.msgs.map(juizMsgHtml).join("")}${J.busy ? `<div class="msg juiz loading"><div class="who">Juiz(a) simulado(a)</div><span class="spinner dark" aria-hidden="true"></span> Está formulando a pergunta…</div>` : ""}</div>
    ${!started ? `<button class="btn" id="j-iniciar" ${J.busy ? "disabled" : ""}>Iniciar simulação</button>`
      : J.encerrada ? `<button class="btn ghost" id="j-nova">Nova rodada</button>`
      : `<label for="j-resp">Sua resposta</label><textarea id="j-resp" placeholder="Responda com base nos fatos e documentos do caso" ${J.busy ? "disabled" : ""}></textarea>
         <div class="row" style="margin-top:10px"><button class="btn" id="j-enviar" ${J.busy ? "disabled" : ""}>Responder</button><button class="btn ghost" id="j-encerrar" ${J.busy ? "disabled" : ""}>Encerrar rodada</button></div>`}`;
  const chat = $(".chat", el); chat.scrollTop = chat.scrollHeight;
  $("#j-iniciar")?.addEventListener("click", () => juizTurn(false));
  $("#j-nova")?.addEventListener("click", () => { Object.assign(J, { historico: [], msgs: [], feitas: 0, encerrada: false, falha: null }); renderJuiz(); });
  $("#j-encerrar")?.addEventListener("click", () => juizTurn(true));
  $("#j-enviar")?.addEventListener("click", () => {
    const texto = $("#j-resp").value.trim();
    if (!texto) return toast("Escreva uma resposta");
    J.historico.push({ papel: "estagiario", texto }); J.msgs.push({ papel: "estagiario", texto });
    juizTurn(false);
  });
}
async function juizTurn(encerrar) {
  const caso = J.caso;
  J.busy = true; renderJuiz();
  try {
    const r = await api(`/api/casos/${encodeURIComponent(caso)}/simulacao`, { method: "POST", body: { historico: J.historico, encerrar } });
    if (J.caso !== caso) return;
    const m = r.mensagem;
    J.msgs.push(m);
    if (m.pergunta) J.historico.push({ papel: "juiz", texto: m.pergunta });
    Object.assign(J, { feitas: r.perguntas_feitas, max: r.max_perguntas, modo: r.modo, falha: r.falha_ia, aviso: r.aviso, encerrada: !!m.encerrada });
  } catch (e) { toast("Erro na simulação: " + e.message); }
  finally { J.busy = false; if (J.caso === caso) renderJuiz(); }
}

/* ---------- Orientações ---------- */
function oriHtml(o) {
  const L = (arr) => (arr || []).length ? `<ul>${arr.map((x) => `<li>${esc(typeof x === "string" ? x : x.item)}</li>`).join("")}</ul>` : `<p class="empty">—</p>`;
  return `
    <div class="row" style="margin-bottom:8px"><span class="tag purple">Orientação interna simulada</span>${o.vigente ? `<span class="tag green">Vigente</span>` : `<span class="tag red">Substituída${o.substituida_por ? " por " + esc(o.substituida_por) : ""}</span>`}</div>
    ${!o.vigente && o.substituida_por ? `<div class="alert warn"><strong>Versão antiga</strong>Esta versão não é usada nas buscas. ${srcChip({ tipo: "orientacao", id: o.substituida_por, rotulo: "Abrir versão vigente " + o.substituida_por })}</div>` : ""}
    <dl class="kv"><dt>Área</dt><dd>${esc(o.area)}</dd><dt>Tipo</dt><dd>${esc(o.tipo_demanda || "Todos da área")}</dd>
    ${(o.fatos_gatilho || []).length ? `<dt>Aplica-se quando</dt><dd>${o.fatos_gatilho.map((k) => esc(fatoDesc(k))).join("; ")}</dd>` : ""}
    <dt>Versão</dt><dd>${esc(o.versao)} · vigente desde ${fmtDate(o.vigente_desde)}</dd><dt>Fonte</dt><dd>${esc(o.fonte)}</dd></dl>
    <h3 style="margin-top:14px">Texto</h3><p>${esc(o.texto)}</p>
    <h3>Documentos exigidos</h3>${L((o.documentos_exigidos || []).map(docName))}
    <h3>Informações a confirmar</h3>${L(o.informacoes_confirmar)}
    <h3>Próximos passos</h3>${L(o.proximos_passos)}
    <h3>Checklist da petição inicial</h3>${L(o.checklist_peticao)}
    ${(o.casos_relacionados || []).length ? `<h3>Casos da mesma categoria</h3><div>${o.casos_relacionados.map((id) => srcChip({ tipo: "caso", id })).join("")}</div>` : ""}`;
}
async function viewOrientacoes() {
  const r = await api("/api/orientacoes");
  const list = Array.isArray(r) ? r : r.orientacoes || [];
  view().innerHTML = `<h1>Orientações internas</h1><p class="sub">Orientações fictícias que fundamentam as sugestões. Somente versões vigentes entram na busca.</p>
    <div class="grid g3">${list.map((o) => `<div class="card" style="margin:0"><div class="row"><span class="tag purple">${esc(o.id)}</span>${o.vigente === 0 || o.vigente === false ? `<span class="tag red">Substituída</span>` : `<span class="tag green">Vigente</span>`}</div>
      <h3 style="margin-top:10px">${esc(o.titulo)}</h3><div class="meta">${esc(o.area)}${o.tipo_demanda ? " · " + esc(o.tipo_demanda) : ""} · v${esc(o.versao)} · desde ${fmtDate(o.vigente_desde)}</div>
      <div style="margin-top:10px"><a class="btn ghost small" href="#/orientacao/${encodeURIComponent(o.id)}">Abrir</a></div></div>`).join("")}</div>`;
}
async function viewOrientacaoPage(id) {
  const o = await api(`/api/orientacoes/${encodeURIComponent(id)}`);
  view().innerHTML = `<div class="row"><div><h1>${esc(o.titulo)}</h1><p class="sub">${esc(o.id)}</p></div><span class="spacer"></span><a class="btn ghost" href="#/orientacoes">← Orientações</a></div><div class="card">${oriHtml(o)}</div>`;
}

/* ---------- Indicadores ---------- */
const I = { area: "", tipo: "" };
async function viewIndicadores() {
  const v = S.vocab;
  const qs = new URLSearchParams(Object.entries(I).filter(([, x]) => x));
  const r = await api("/api/indicadores?" + qs);
  const cats = ["Favorável", "Parcialmente favorável", "Desfavorável", "Acordo"], colors = { "Favorável": "var(--green)", "Parcialmente favorável": "#5cc7a3", "Desfavorável": "var(--red)", "Acordo": "var(--purple)" };
  view().innerHTML = `<h1>Indicadores de resultados</h1><p class="sub">Estatísticas descritivas dos registros. Não há probabilidade de vitória para casos novos.</p>
    <div class="alert warn"><strong>${esc(r.aviso)}</strong>Dados de ${fmtDate(r.data_dos_dados)}. Correlação não é causa.</div>
    <div class="card"><div class="grid g3">
      <div><label for="i-area">Área</label><select id="i-area">${selectOpts(v.areas, I.area, "Todas")}</select></div>
      <div><label for="i-tipo">Tipo de demanda</label><select id="i-tipo">${selectOpts(I.area ? v.tipos[I.area] || [] : [...new Set(Object.values(v.tipos).flat())], I.tipo, "Todos")}</select></div>
      <div><label>Filtros aplicados</label><div style="padding-top:8px">${r.filtros.area || r.filtros.tipo ? [r.filtros.area, r.filtros.tipo].filter(Boolean).map((x) => `<span class="tag purple">${esc(x)}</span>`).join(" ") : `<span class="tag">Nenhum (todos os casos)</span>`}</div></div>
    </div></div>
    <div class="grid g4" style="margin-top:16px">
      <div class="card stat p"><div class="n">${r.total_filtrado}</div><div class="l">Casos no filtro</div></div>
      <div class="card stat k"><div class="n">${r.excluidos.em_andamento_ou_sem_resultado}</div><div class="l">Excluídos: em andamento / sem resultado</div></div>
      <div class="card stat a"><div class="n">${r.excluidos.indeterminado}</div><div class="l">Excluídos: resultado indeterminado</div></div>
      <div class="card stat g"><div class="n">${r.denominador}</div><div class="l">Incluídos no cálculo (denominador)</div></div>
    </div>
    <div class="card" style="margin-top:16px"><h2>Resultados registrados</h2>
      ${r.amostra_suficiente ? "" : `<div class="alert warn"><strong>Amostra insuficiente</strong>${esc(r.mensagem)} (mínimo de ${r.minimo_amostra} casos com resultado).</div>`}
      <table><thead><tr><th>Resultado</th><th>Casos</th>${r.percentuais ? "<th>% do denominador</th><th></th>" : ""}</tr></thead><tbody>
      ${cats.map((k) => `<tr><td>${esc(k)}</td><td>${r.contagens[k] ?? 0}</td>${r.percentuais ? `<td>${(r.percentuais[k] ?? 0).toFixed(1)}%</td><td style="width:40%"><div class="bar"><span style="width:${r.percentuais[k] ?? 0}%;background:${colors[k]}"></span></div></td>` : ""}</tr>`).join("")}
      </tbody></table>
      <p class="hint">Acordos são contados separadamente e não como vitórias. ${r.amostra_suficiente ? esc(r.mensagem || "") : ""}</p>
    </div>
    ${(r.frequencia_documentos_favoraveis || []).length ? `<div class="card"><h2>Documentos observados nos casos do cálculo</h2><div class="alert warn"><strong>Atenção</strong>${esc(r.aviso_causalidade)}</div>
      <table class="resp"><thead><tr><th>Documento</th><th>Casos com o documento</th><th>Destes, favoráveis</th></tr></thead><tbody>${r.frequencia_documentos_favoraveis.map((d) => `<tr><td>${esc(d.nome)}</td><td>${d.casos_com_documento}</td><td>${d.casos_favoraveis}</td></tr>`).join("")}</tbody></table></div>` : ""}`;
  $("#i-area").onchange = (e) => { I.area = e.target.value; I.tipo = ""; viewIndicadores(); };
  $("#i-tipo").onchange = (e) => { I.tipo = e.target.value; viewIndicadores(); };
}

/* ---------- Gaveta de fontes ---------- */
async function openDrawer(tipo, id) {
  $("#drawer").classList.remove("hidden"); $("#drawer-backdrop").classList.remove("hidden");
  $("#drawer-title").textContent = (tipo === "caso" ? "Fonte: caso " : "Fonte: orientação ") + id;
  $("#drawer-body").innerHTML = `<p class="empty">Carregando…</p>`;
  try {
    if (tipo === "caso") $("#drawer-body").innerHTML = casoHtml(await api(`/api/casos/${encodeURIComponent(id)}`), false);
    else { const o = await api(`/api/orientacoes/${encodeURIComponent(id)}`); $("#drawer-body").innerHTML = `<h2>${esc(o.titulo)}</h2>` + oriHtml(o); }
  } catch (e) { $("#drawer-body").innerHTML = `<div class="alert danger"><strong>Fonte não encontrada</strong>${esc(e.message)}</div>`; }
}
function closeDrawer() { $("#drawer").classList.add("hidden"); $("#drawer-backdrop").classList.add("hidden"); }

document.addEventListener("click", (e) => {
  const s = e.target.closest("[data-src-id]");
  if (s) { e.preventDefault(); openDrawer(s.dataset.srcTipo, s.dataset.srcId); return; }
  const g = e.target.closest("[data-go]");
  if (g) { location.hash = g.dataset.go; closeDrawer(); }
  if (e.target.closest("#drawer a[href^='#']")) closeDrawer();
});
$("#drawer-close").onclick = closeDrawer;
$("#drawer-backdrop").onclick = closeDrawer;
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });
$("#menu-btn").onclick = () => $("#sidebar").classList.toggle("open");

function showLogin() {
  S.user = null;
  $("#login").classList.remove("hidden");
  $("#user-box").classList.add("hidden");
  closeDrawer();
  $("#l-user").focus();
}
async function boot(user) {
  S.user = user;
  [S.vocab, S.usuarios] = await Promise.all([api("/api/vocabulario"), api("/api/usuarios").then((r) => r.usuarios)]);
  $("#user-nome").textContent = user.nome;
  $("#user-box").classList.remove("hidden");
  $("#login").classList.add("hidden");
  router();
}
$("#login-form").onsubmit = async (e) => {
  e.preventDefault();
  const erro = $("#login-erro"); erro.classList.add("hidden");
  try {
    const r = await api("/api/login", { method: "POST", body: { usuario: $("#l-user").value.trim(), senha: $("#l-pass").value } });
    $("#l-pass").value = "";
    await boot(r.usuario);
  } catch (err) { erro.textContent = err.message; erro.classList.remove("hidden"); }
};
$("#btn-sair").onclick = async () => {
  try { await api("/api/logout", { method: "POST" }); } catch (_) {}
  Object.assign(S, { draft: null, editId: null, result: null, prev: null, diff: null, review: null, minuta: "" });
  Object.assign(J, { caso: null, historico: [], msgs: [] });
  view().innerHTML = "";
  showLogin();
};

(async function init() {
  try {
    S.status = await api("/api/status");
    const m = $("#modo-ia");
    if (S.status.modo === "ia") { m.className = "modo-ia ia"; m.innerHTML = `IA ao vivo (${esc(S.status.provedor)})<br><span class="meta" style="color:#9a95bd">${esc(S.status.modelo || "")}</span>`; }
    else { m.className = "modo-ia demo"; m.innerHTML = `Modo demonstração<br><span style="color:#9a95bd">Respostas por regras determinísticas, sem modelo de IA.</span>`; }
  } catch (e) { view().innerHTML = `<div class="alert danger"><strong>Backend indisponível</strong>${esc(e.message)}</div>`; return; }
  window.addEventListener("hashchange", router);
  let user = null;
  try { user = (await api("/api/me")).usuario; } catch (_) {}
  if (!user) return showLogin();
  try { await boot(user); } catch (e) { view().innerHTML = `<div class="alert danger"><strong>Erro ao carregar</strong>${esc(e.message)}</div>`; }
})();
