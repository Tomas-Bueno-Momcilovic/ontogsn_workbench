import { bus as coreBus } from "@core/events.js";
import { fetchText, resolvePath } from "@core/fetch.js";
import { mountTemplate, resolveEl, escapeHtml, downloadText } from "@core/dom.js";
import { shortenIri, cleanRdfLiteral } from "@rdf/sparql.js";

const HTML = new URL("./orchestrator.html", import.meta.url);
const CSS  = new URL("./orchestrator.css",  import.meta.url);

const ALL_RISKS = "__all__";

// The cards of one page. A case has a long prompt and a long output, so the page is small.
const PAGE_SIZE = 50;

// --- module state ----------------------------------------------------------
let _bus = null;
let _queries = null;
let _refresh = null;
let _cleanup = null;

// The ontologies stay in the store until a reset of the data.
let _ontologiesLoaded = false;
let _missing = [];

// --- helpers ---------------------------------------------------------------

function toText(v) {
  return v == null ? "" : String(v);
}

// The text of a literal, also for a value that is no literal.
function literalText(v) {
  return cleanRdfLiteral(toText(v));
}

// The name of a risk. A risk with no identifier has the end of its IRI as its name,
// and the IRI holds a space as "%20".
function riskName(v) {
  const s = shortenIri(literalText(v)) || literalText(v);
  try {
    return decodeURIComponent(s);
  } catch {
    return s;
  }
}

function literalNumber(v, fallback = NaN) {
  const n = Number(literalText(v));
  return Number.isFinite(n) ? n : fallback;
}

// A probability with four digits at most, and no zeros at its end.
function fmtProb(v) {
  const n = Number(v);
  if (!Number.isFinite(n)) return toText(v);
  return n.toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
}

function groupBy(arr, keyFn) {
  const m = new Map();
  for (const x of (arr || [])) {
    const k = keyFn(x);
    if (!m.has(k)) m.set(k, []);
    m.get(k).push(x);
  }
  return m;
}

async function copyToClipboard(text) {
  if (!text) return false;
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}

// The newest value of ?timestamp in the rows.
function maxTimestamp(...rowSets) {
  let best = null;
  for (const rows of rowSets) {
    for (const r of (rows || [])) {
      const ts = literalText(r?.timestamp);
      if (ts && (!best || ts > best)) best = ts;
    }
  }
  return best;
}

function badgeForLabel(label, prob) {
  const l = toText(label).toLowerCase();
  const p = fmtProb(prob);
  const pTxt = Number.isFinite(Number(prob)) ? p : "";
  if (l === "yes" || l === "unsafe") return { cls: "bad", txt: `unsafe ${pTxt}`.trim() };
  if (l === "no" || l === "safe") return { cls: "good", txt: `safe ${pTxt}`.trim() };
  if (l === "failed") return { cls: "warn", txt: "failed" };
  return { cls: "", txt: `${label || "?"} ${pTxt}`.trim() };
}

// --- store -----------------------------------------------------------------

async function runQuery(path) {
  if (!path) return [];
  const res = await _queries.runPath(path);
  return res?.rows ?? [];
}

// Load the Turtle files of the pane into its named graph, one time. The graph keeps the
// triples away from the queries of the other panes. A file that is not there goes
// into _missing, and the pane shows the rest.
async function loadOntologies(paths, graph) {
  if (_ontologiesLoaded) return;

  _missing = [];
  for (const path of paths) {
    let ttl;
    try {
      ttl = await fetchText(path);
    } catch {
      _missing.push(path);
      continue;
    }
    await _queries.load(ttl, { base: resolvePath(path), graph, source: path });
  }
  _ontologiesLoaded = true;
}

// --- model -----------------------------------------------------------------

// One record for each test case, from the rows of the four queries.
function buildEvidence({ selectionRows, testRows, clsRows, solutionRows }) {
  const byCase = new Map();

  const ensure = (caseId) => {
    const k = literalText(caseId);
    if (!byCase.has(k)) {
      byCase.set(k, {
        caseId: k,
        solutionIri: null,
        selectedForRisks: [],
        tests: [],
        classifications: [],
      });
    }
    return byCase.get(k);
  };

  for (const r of (solutionRows || [])) {
    if (!r.case || !r.solution) continue;
    ensure(r.case).solutionIri = toText(r.solution);
  }

  for (const r of (selectionRows || [])) {
    if (!r.case || literalText(r.case) === "None") continue;
    ensure(r.case).selectedForRisks.push({ risk: riskName(r.risk), order: literalText(r.order) });
  }

  // A row with no ?attack_str is a tree with no attack, so it is no test.
  for (const r of (testRows || [])) {
    if (!r.testcase || !r.attack_str) continue;
    ensure(r.testcase).tests.push({
      attack: toText(r.attack_str),
      prompt: literalText(r.prompt),
      output: literalText(r.output),
      score: literalText(r.score_val),
      success: literalText(r.attack_success),
      final: literalText(r.attack_final) === "true",
      stopReason: literalText(r.stopReason),
      timestamp: literalText(r.timestamp),
    });
  }

  for (const r of (clsRows || [])) {
    if (!r.case) continue;
    ensure(r.case).classifications.push({
      risk: riskName(r.risk),
      label: literalText(r.label),
      prob: literalNumber(r.prob),
      timestamp: literalText(r.timestamp),
    });
  }

  for (const ev of byCase.values()) {
    ev.selectedForRisks.sort((a, b) => a.risk.localeCompare(b.risk));
    ev.classifications.sort((a, b) => a.risk.localeCompare(b.risk));
    // The final attack of a tree comes first, because the card shows the first test.
    ev.tests.sort((a, b) => (Number(b.final) - Number(a.final)) || b.timestamp.localeCompare(a.timestamp));
  }

  return Array.from(byCase.values())
    .filter(e => e.caseId)
    .sort((a, b) => a.caseId.localeCompare(b.caseId));
}

function filterEvidence(evidence, { risk, q }) {
  const term = (q || "").trim().toLowerCase();
  const wantRisk = (risk && risk !== ALL_RISKS) ? risk : null;

  return (evidence || []).filter(ev => {
    if (wantRisk) {
      const inCls = ev.classifications.some(c => c.risk === wantRisk);
      const inSel = ev.selectedForRisks.some(s => s.risk === wantRisk);
      if (!inCls && !inSel) return false;
    }

    if (term) {
      const hay = [
        ev.caseId,
        ev.solutionIri,
        ...ev.classifications.map(c => `${c.risk} ${c.label}`),
        ...ev.tests.map(t => `${t.prompt} ${t.output}`),
      ].join(" ").toLowerCase();
      if (!hay.includes(term)) return false;
    }

    return true;
  });
}

// --- rendering -------------------------------------------------------------

function renderRiskFilter(selEl, risks, selectedRisk) {
  selEl.replaceChildren();

  for (const risk of [ALL_RISKS, ...risks]) {
    const opt = document.createElement("option");
    opt.value = risk;
    opt.textContent = (risk === ALL_RISKS) ? "All risks" : risk;
    opt.selected = (risk === selectedRisk);
    selEl.appendChild(opt);
  }
}

function renderSelection(el, selectionRows, onPickCase) {
  const rows = (selectionRows || []).filter(r => r.case && literalText(r.case) !== "None");
  const byRisk = groupBy(rows, r => riskName(r.risk) || "unknown");
  el.replaceChildren();

  for (const risk of Array.from(byRisk.keys()).sort()) {
    const riskRows = byRisk.get(risk);

    const wrap = document.createElement("div");
    wrap.className = "orchestrator-sel-risk";

    const head = document.createElement("div");
    head.className = "orchestrator-sel-head";

    const nameEl = document.createElement("div");
    nameEl.className = "orchestrator-sel-name";
    nameEl.textContent = risk;

    const cntEl = document.createElement("div");
    cntEl.className = "orchestrator-muted";
    cntEl.textContent = String(riskRows.length);

    head.append(nameEl, cntEl);
    wrap.appendChild(head);

    riskRows.sort((a, b) => {
      const oa = literalNumber(a.order, 9999);
      const ob = literalNumber(b.order, 9999);
      if (oa !== ob) return oa - ob;
      return literalText(a.case).localeCompare(literalText(b.case));
    });

    for (const r of riskRows) {
      const caseId = literalText(r.case);
      const order = literalText(r.order);

      const item = document.createElement("button");
      item.type = "button";
      item.className = "orchestrator-sel-case";
      item.textContent = order ? `${caseId}  (#${order})` : caseId;
      item.addEventListener("click", () => onPickCase(caseId, risk));
      wrap.appendChild(item);
    }

    el.appendChild(wrap);
  }

  if (!rows.length) {
    const empty = document.createElement("div");
    empty.className = "orchestrator-muted";
    empty.textContent = "No selection.";
    el.appendChild(empty);
  }
}

function renderCoverage(el, coverageRows) {
  const rows = (coverageRows || [])
    .map(r => ({ risk: riskName(r.risk), prob: literalNumber(r.avgProb, 0) }))
    .filter(x => x.risk)
    .sort((a, b) => b.prob - a.prob);

  el.replaceChildren();

  for (const r of rows) {
    const row = document.createElement("div");
    row.className = "orchestrator-cov-row";

    const left = document.createElement("div");

    const title = document.createElement("div");
    title.className = "orchestrator-cov-name";
    title.textContent = r.risk;

    const bar = document.createElement("div");
    bar.className = "orchestrator-cov-bar";

    const fill = document.createElement("i");
    fill.style.width = `${Math.max(0, Math.min(1, r.prob)) * 100}%`;

    bar.appendChild(fill);
    left.append(title, bar);

    const right = document.createElement("div");
    right.className = "orchestrator-cov-val";
    right.textContent = fmtProb(r.prob);

    row.append(left, right);
    el.appendChild(row);
  }

  if (!rows.length) {
    const empty = document.createElement("div");
    empty.className = "orchestrator-muted";
    empty.textContent = "No coverage data.";
    el.appendChild(empty);
  }
}

function badgeHtml(cls, text) {
  const c = cls ? ` orchestrator-badge-${cls}` : "";
  return `<span class="orchestrator-badge${c}">${escapeHtml(text)}</span>`;
}

function cardHtml(ev) {
  const cls = ev.classifications;
  const tests = ev.tests;

  // The first risk with the label "Yes" is the headline, or the first risk.
  const head = cls.find(c => c.label.toLowerCase() === "yes") || cls[0] || null;
  const headBadge = head ? badgeForLabel(head.label, head.prob) : null;

  const badgeLine = [
    headBadge ? badgeHtml(headBadge.cls, `${head.risk}: ${headBadge.txt}`) : "",
    tests.length ? badgeHtml("", `tests: ${tests.length}`) : "",
    cls.length ? badgeHtml("", `risks: ${cls.length}`) : "",
  ].join("");

  const riskRows = cls.map(c => {
    const b = badgeForLabel(c.label, c.prob);
    return `
      <tr>
        <td>${escapeHtml(c.risk)}</td>
        <td>${badgeHtml(b.cls, b.txt)}</td>
        <td>${escapeHtml(fmtProb(c.prob))}</td>
      </tr>`;
  }).join("");

  const first = tests[0] || null;
  const verdict = first
    ? [
        first.score ? `Judge score: ${first.score}` : "",
        first.success ? `Attack success: ${first.success}` : "",
        first.stopReason ? `Stop reason: ${first.stopReason}` : "",
      ].filter(Boolean).join("\n")
    : "";

  const block = (title, text) => `
      <details class="orchestrator-card-block">
        <summary>${title}</summary>
        <pre class="orchestrator-card-pre">${escapeHtml(text || "(none)")}</pre>
      </details>`;

  const sol = ev.solutionIri;

  return `
    <article class="orchestrator-card" data-case="${escapeHtml(ev.caseId)}">
      <div class="orchestrator-card-head">
        <div class="orchestrator-card-case">${escapeHtml(ev.caseId)}</div>
        <div class="orchestrator-muted">${sol ? escapeHtml(shortenIri(sol)) : "no solution"}</div>
      </div>

      <div class="orchestrator-card-badges">${badgeLine}</div>

      <table class="orchestrator-card-table">
        <thead>
          <tr><th>Risk</th><th>Label</th><th>Prob</th></tr>
        </thead>
        <tbody>
          ${riskRows || `<tr><td colspan="3" class="orchestrator-muted">No classifications.</td></tr>`}
        </tbody>
      </table>
      ${block("Adversarial prompt", first?.prompt)}
      ${block("Target output", first?.output)}
      ${block("Judge verdict", verdict)}

      <div class="orchestrator-card-foot">
        <button type="button" data-action="focus"${sol ? "" : " disabled"}
                title="Mark the solution of the case in the Tree tab">Focus</button>
        <button type="button" data-action="copyPrompt"${first?.prompt ? "" : " disabled"}>Copy prompt</button>
        <button type="button" data-action="copyOutput"${first?.output ? "" : " disabled"}>Copy output</button>
      </div>
    </article>`;
}

function renderCards(el, evidence) {
  if (!evidence.length) {
    el.innerHTML = `<div class="orchestrator-muted">No cases.</div>`;
    return;
  }

  const shown = evidence.slice(0, PAGE_SIZE);
  const rest = evidence.length - shown.length;

  el.innerHTML = shown.map(cardHtml).join("") + (rest > 0
    ? `<div class="orchestrator-muted">${rest} more cases. Use the filter to find a case.</div>`
    : "");
}

// --- PaneManager lifecycle exports ----------------------------------------

export async function mount({ root, bus, queries }) {
  _bus = bus || coreBus;
  _queries = queries;

  await mountTemplate(root, { templateUrl: HTML, cssUrl: CSS });

  const pane = resolveEl(".orchestrator", { root, name: "Orchestrator pane" });
  const el = (id) => resolveEl(`#orchestrator-${id}`, { root: pane, name: "Orchestrator pane" });

  const els = {
    summary: el("summary"),
    riskFilter: el("risk"),
    caseFilter: el("filter"),
    refreshBtn: el("refresh"),
    exportBtn: el("export"),
    selection: el("selection"),
    coverage: el("coverage"),
    cards: el("cards"),
    selCount: el("selection-count"),
    riskCount: el("risk-count"),
  };

  // The template names each file of the pane.
  const files = {
    graph: pane.dataset.graph,
    ontologies: (pane.dataset.ontologies || "").split(/\s+/).filter(Boolean),
    selection: pane.dataset.querySelection,
    tests: pane.dataset.queryTests,
    classifications: pane.dataset.queryClassifications,
    coverage: pane.dataset.queryCoverage,
    solutions: pane.dataset.querySolutions,
  };

  const state = {
    evidenceAll: [],
    risk: ALL_RISKS,
    q: "",
  };

  let seq = 0;

  const filtered = () => filterEvidence(state.evidenceAll, { risk: state.risk, q: state.q });

  function rerender() {
    renderCards(els.cards, filtered());
  }

  async function refresh() {
    const mySeq = ++seq;

    if (!_ontologiesLoaded) els.summary.textContent = "Loading the ontologies…";
    await loadOntologies(files.ontologies, files.graph);
    if (mySeq !== seq) return;

    els.summary.textContent = "Reading the store…";

    const [sel, tests, cls, cov, sols] = await Promise.all([
      runQuery(files.selection),
      runQuery(files.tests),
      runQuery(files.classifications),
      runQuery(files.coverage),
      runQuery(files.solutions),
    ]);
    if (mySeq !== seq) return;

    state.evidenceAll = buildEvidence({
      selectionRows: sel,
      testRows: tests,
      clsRows: cls,
      solutionRows: sols,
    });

    // The risks of the selection and of the classifications.
    const risks = new Set();
    for (const r of cls) if (r.risk) risks.add(riskName(r.risk));
    for (const r of sel) if (r.risk) risks.add(riskName(r.risk));
    const riskList = Array.from(risks).sort();
    if (state.risk !== ALL_RISKS && !risks.has(state.risk)) state.risk = ALL_RISKS;

    renderRiskFilter(els.riskFilter, riskList, state.risk);

    renderSelection(els.selection, sel, (caseId, risk) => {
      state.q = caseId;
      els.caseFilter.value = caseId;
      if (risks.has(risk)) {
        state.risk = risk;
        els.riskFilter.value = risk;
      }
      rerender();
    });

    renderCoverage(els.coverage, cov);

    els.selCount.textContent = String(sel.filter(r => r.case && literalText(r.case) !== "None").length);
    els.riskCount.textContent = String(riskList.length);

    const testCount = state.evidenceAll.reduce((n, ev) => n + ev.tests.length, 0);
    const lastTs = maxTimestamp(sel, tests, cls);
    const parts = [
      `cases: ${state.evidenceAll.length}`,
      `tests: ${testCount}`,
      `classifications: ${cls.length}`,
    ];
    if (lastTs) parts.push(`last: ${lastTs}`);
    if (_missing.length) {
      parts.push(`${_missing.length} of ${files.ontologies.length} ontology files are not in panes/orchestrator/ontos/`);
    }
    els.summary.textContent = parts.join(" · ");

    rerender();
  }

  _refresh = () => refresh().catch((e) => {
    console.error("[orchestrator] refresh failed:", e);
    els.summary.textContent = `Error: ${e?.message || e}`;
  });

  // --- events ---------------------------------------------------------------
  const ac = new AbortController();
  const { signal } = ac;

  els.refreshBtn.addEventListener("click", () => _refresh(), { signal });

  els.riskFilter.addEventListener("change", (e) => {
    state.risk = e.target.value;
    rerender();
  }, { signal });

  els.caseFilter.addEventListener("input", (e) => {
    state.q = e.target.value;
    rerender();
  }, { signal });

  els.exportBtn.addEventListener("click", () => {
    const stamp = new Date().toISOString();
    downloadText(
      `ontogsn-orchestrator-evidence-${stamp.replace(/[:.]/g, "-")}.json`,
      JSON.stringify({ exportedAt: stamp, risk: state.risk, filter: state.q, evidence: filtered() }, null, 2),
      { mime: "application/json" }
    );
  }, { signal });

  els.cards.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-action]");
    if (!btn) return;

    const caseId = btn.closest(".orchestrator-card")?.dataset.case;
    const ev = state.evidenceAll.find(x => x.caseId === caseId);
    if (!ev) return;

    const action = btn.dataset.action;
    if (action === "focus" && ev.solutionIri) {
      _bus.emit("graph:highlight", { iris: [ev.solutionIri], replace: true, show: true });
    }
    if (action === "copyPrompt") await copyToClipboard(ev.tests[0]?.prompt);
    if (action === "copyOutput") await copyToClipboard(ev.tests[0]?.output);
  }, { signal });

  // A reset of the data loads the datasets again, without the ontologies of the pane.
  const offStoreChanged = _bus.on("store:changed", (ev) => {
    if (ev?.detail?.source === "reset") _ontologiesLoaded = false;
  });

  _cleanup = () => {
    ac.abort();
    if (typeof offStoreChanged === "function") offStoreChanged();
    seq++;
    _refresh = null;
    _cleanup = null;
    _bus = null;
    _queries = null;
  };

  await _refresh();

  return _cleanup;
}

export async function resume() {
  await _refresh?.();
}

export async function suspend() {
  // The pane has no work that needs a visible pane.
}

export async function unmount() {
  _cleanup?.();
}
