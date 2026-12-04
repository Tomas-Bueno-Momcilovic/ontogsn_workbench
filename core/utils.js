import { APP } from "@core/app.config.js";

// Cache fetched text by normalized URL
const _textCache = new Map();   // key: url.href -> string
const _cssLinked = new Set();   // key: url.href -> true

// --- Paths ----------------------------------------------------------------

// The import map in index.html is the one place that knows where the folders are.
// Code and HTML name a file through an alias of that map: "@data/queries/read_graph.sparql".
// A path with no alias is a path from the store, and it is relative to the data folder.
// The result is an absolute URL.
export function resolvePath(path) {
  if (path instanceof URL) return path.href;

  const s = String(path ?? "").trim();
  if (!s) throw new Error("resolvePath: the path is empty");

  // Already an absolute URL (http:, https:, data:, blob:, etc.)
  if (/^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(s)) return s;

  if (s.startsWith("@")) return import.meta.resolve(s);

  return import.meta.resolve("@data/" + s.replace(/^(\.?\/)+/, ""));
}

// --- Fetch ----------------------------------------------------------------

// The development flag of core/app.config.js sets the default for each request.
//   dev true:  each request goes to the network, so an edited file shows after a reload
//              of the page, or the next time that a pane reads it.
//   dev false: the HTTP cache of the browser answers, and a file is read one time
//              for each page load.
// A call site passes no fetch parameters.
const DEV = APP.dev === true;

// Fetch a text file. The path goes through resolvePath().
export async function fetchText(path, { cache = DEV ? "no-store" : "default", bust = DEV } = {}) {
  const u = new URL(resolvePath(path));
  const key = u.href;

  const memoize = (!bust && cache !== "no-store");

  if (memoize && _textCache.has(key)) return _textCache.get(key);

  const reqUrl = new URL(u.href);
  if (bust) reqUrl.searchParams.set("v", String(performance.timeOrigin));

  const res = await fetch(reqUrl.href, { cache });
  if (!res.ok) throw new Error(`Fetch failed ${res.status} for ${reqUrl.href}`);

  const txt = (await res.text()).replace(/^\uFEFF/, "");
  if (memoize) _textCache.set(key, txt);
  return txt;
}

export function asBool(v) {
  if (v == null) return null;
  const s = String(v).trim().toLowerCase();
  if (s === "true") return true;
  if (s === "false") return false;
  return null;
}

export function asBoolText(v) {
  if (v == null) return "";
  const s = String(v).trim().toLowerCase();
  if (s === "true" || s === "false") return s;
  return String(v);
}

export function pickBindingValue(row, name, fallback = "") {
  const cell = row?.[name];
  return cell?.value ?? fallback;
}

export function sparqlIri(iri) {
  const s = String(iri ?? "").trim();
  if (!s) return "";
  if (/[<>\s]/.test(s)) throw new Error(`Invalid IRI for SPARQL: ${s}`);
  return `<${s}>`;
}

const _onceTextCache = new Map(); // key: resolved URL -> text

// Fetch a file one time for each page load, then answer from memory.
export async function fetchTextCached(path) {
  const key = resolvePath(path);
  if (_onceTextCache.has(key)) return _onceTextCache.get(key);
  const txt = await fetchText(key);
  _onceTextCache.set(key, txt);
  return txt;
}

/**
 * Load an HTML file and return a fresh DocumentFragment each call.
 */
async function loadTemplate(url) {
  const html = await fetchText(url);
  const tpl = document.createElement("template");
  tpl.innerHTML = html.trim();
  return tpl.content.cloneNode(true);
}

/**
 * Ensure a stylesheet is linked only once.
 */
export function ensureCss(href) {
  const key = resolvePath(href);

  if (_cssLinked.has(key)) return;

  // If already present in DOM (e.g., added by another module), record and exit.
  for (const l of document.querySelectorAll('link[rel="stylesheet"]')) {
    try {
      if (new URL(l.href, document.baseURI).href === key) {
        _cssLinked.add(key);
        return;
      }
    } catch { /* ignore */ }
  }

  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = key;
  document.head.appendChild(link);

  _cssLinked.add(key);
}

const _scripts = new Map();     // key: url.href -> Promise

// Load a classic script one time. A pane calls it for a library that sets a global name,
// so that the page does not fetch the library before the pane opens.
export function ensureScript(src) {
  const key = resolvePath(src);

  if (!_scripts.has(key)) {
    _scripts.set(key, new Promise((resolve, reject) => {
      const el = document.createElement("script");
      el.src = key;
      el.onload = () => resolve();
      el.onerror = () => {
        _scripts.delete(key);
        reject(new Error(`The script did not load: ${key}`));
      };
      document.head.appendChild(el);
    }));
  }

  return _scripts.get(key);
}

/**
 * Convenience: ensureCss + mount template into root.
 */
export async function mountTemplate(rootEl, {
  templateUrl = null, // OPTIONAL now
  cssUrl = null,      // already optional
  replace = true
} = {}) {
  if (!rootEl) return null;

  if (cssUrl) {
    const arr = Array.isArray(cssUrl) ? cssUrl : [cssUrl];
    for (const u of arr) ensureCss(u);
  }

  // If no templateUrl provided, do nothing template-wise (CSS-only mount).
  if (!templateUrl) return rootEl;

  const frag = await loadTemplate(templateUrl);
  if (replace) rootEl.replaceChildren(frag);
  else rootEl.appendChild(frag);

  return rootEl;
}

export function resolveEl(mount, { root = document, required = true, name = "mount" } = {}) {
  const rootEl = (typeof root === "string") ? document.querySelector(root) : root;
  const el = (typeof mount === "string") ? rootEl?.querySelector(mount) : mount;

  if (!el && required) {
    const where = rootEl ? "" : " (root not found)";
    throw new Error(`${name}: ${typeof mount === "string" ? `"${mount}"` : "(element)"} not found${where}`);
  }
  return el;
}

export function exposeForDebug(name, value, { param = "debug" } = {}) {
  if (new URLSearchParams(location.search).has(param)) {
    window[name] = value;
  }
}

export function addToSetMap(map, key, value) {
  if (!map.has(key)) map.set(key, new Set());
  map.get(key).add(value);
}

export function uid(prefix = "") {
  const id = (globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2));
  return prefix ? `${prefix}${id}` : id;
}

export function splitTokens(raw, re = /[;,]/) {
  return String(raw ?? "")
    .split(re)
    .map(s => s.trim())
    .filter(Boolean);
}

export function downloadText(filename, text, { mime = "text/plain" } = {}) {
  const blob = new Blob([text], { type: mime });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement("a");
  a.href = url;
  a.download = filename;

  (document.body ?? document.documentElement).appendChild(a);
  a.click();
  a.remove();

  setTimeout(() => URL.revokeObjectURL(url), 0);
}


export function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}

export function termToDisplay(cell) {
  if (cell == null) return "";

  // selectBindings() of the query facade returns { value, term }
  const t = cell?.term ?? cell;

  // If we don't have a real RDFJS-like term, fall back to .value or string
  if (!t || typeof t !== "object" || !("termType" in t)) {
    return String(cell?.value ?? cell);
  }

  switch (t.termType) {
    case "NamedNode": return t.value;
    case "BlankNode": return "_:" + t.value;
    case "Literal": {
      const dt = t.datatype?.value;
      const lg = t.language;
      if (lg) return `"${t.value}"@${lg}`;
      if (dt && dt !== "http://www.w3.org/2001/XMLSchema#string") {
        return `"${t.value}"^^${dt}`;
      }
      return t.value;
    }
    default:
      return t.value ?? String(cell?.value ?? cell);
  }
}

export function bindingsToRows(iter) {
  const rows = [];
  for (const b of iter) {
    const obj = {};
    for (const [k, v] of b) obj[k] = termToDisplay(v);
    rows.push(obj);
  }
  return rows;
}

export function readFileText(file, { encoding = "utf-8" } = {}) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(reader.error ?? new Error("FileReader error"));
    reader.onload  = () => resolve(String(reader.result ?? ""));
    reader.readAsText(file, encoding);
  });
}

export function turtleEscapeLiteral(str) {
  return String(str)
    .replace(/(["\\])/g, "\\$1")
    .replace(/\r/g, "\\r")
    .replace(/\n/g, "\\n")
    .replace(/\t/g, "\\t");
}

// For a """long""" literal. A line break can stay, but a backslash and a quote cannot:
// a backslash starts an escape, and a quote at the end runs into the closing quotes.
export function turtleEscapeMultilineLiteral(str) {
  return String(str).replace(/(["\\])/g, "\\$1");
}

export function applyTemplate(template, values) {
  let out = String(template ?? "");
  const obj = values ?? {};
  for (const [rawKey, rawVal] of Object.entries(obj)) {
    // Escape key for regex safety
    const key = String(rawKey).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const re  = new RegExp(`{{${key}}}`, "g");
    const val = String(rawVal ?? "");

    // Use function replacement so "$1", "$&", etc in val are NOT treated specially
    out = out.replace(re, () => val);
  }
  return out;
}

export function shortenIri(iriOrLabel) {
  try {
    const u = new URL(String(iriOrLabel));
    if (u.hash && u.hash.length > 1) return u.hash.slice(1);
    const parts = u.pathname.split("/").filter(Boolean);
    return parts[parts.length - 1] || String(iriOrLabel);
  } catch {
    return String(iriOrLabel ?? "").replace(/^.*[#/]/, "");
  }
}

export function labelWidthPx(text, {
  minW = 44,
  maxW = 180,
  charW = 7.2,
  pad = 12
} = {}) {
  const t = String(text ?? "");
  return Math.min(maxW, Math.max(minW, charW * t.length + pad));
}

function gsnKindFromTypeIri(typeIri) {
  if (!typeIri) return null;
  const t = String(typeIri);

  if (t.endsWith("#Goal")          || t.endsWith("/Goal"))          return "goal";
  if (t.endsWith("#Strategy")      || t.endsWith("/Strategy"))      return "strategy";
  if (t.endsWith("#Solution")      || t.endsWith("/Solution"))      return "solution";
  if (t.endsWith("#Context")       || t.endsWith("/Context"))       return "context";
  if (t.endsWith("#Assumption")    || t.endsWith("/Assumption"))    return "assumption";
  if (t.endsWith("#Justification") || t.endsWith("/Justification")) return "justification";

  return null;
}

export function inferGsnKind(id, labelText, typeIri) {
  const fromType = gsnKindFromTypeIri(typeIri);
  if (fromType) return fromType;

  const txt = String(labelText || id || "");
  const p2  = txt.slice(0, 2).toUpperCase();
  const p1  = txt.charAt(0).toUpperCase();

  if (p2 === "SN") return "solution";
  if (p1 === "S")  return "strategy";
  if (p1 === "C")  return "context";
  if (p1 === "A")  return "assumption";
  if (p1 === "J")  return "justification";

  return "goal";
}

export function firstEl(selectors, { root = document } = {}) {
  const rootEl = (typeof root === "string") ? document.querySelector(root) : root;
  for (const sel of selectors) {
    const el = (typeof sel === "string") ? rootEl?.querySelector(sel) : sel;
    if (el) return el;
  }
  return null;
}

export function safeInvoke(obj, method, ...args) {
  const fn = obj?.[method];
  if (typeof fn !== "function") return;
  try {
    return fn.apply(obj, args);
  } catch (e) {
    console.warn(`[safeInvoke] ${method} failed:`, e);
  }
}

export function cleanRdfLiteral(x) {
  const s = String(x ?? "").trim();

  // matches: "Text"@en  OR  "Text"^^<datatype>
  const m = s.match(/^"([\s\S]*)"(?:@[\w-]+|\^\^.+)?$/);
  return m ? m[1] : s;
}

export function loadLocalBool(key, { defaultValue = true } = {}) {
  const v = localStorage.getItem(String(key));
  if (v == null) return !!defaultValue;
  return v !== "0" && v !== "false";
}

export function saveLocalBool(key, value) {
  localStorage.setItem(String(key), value ? "1" : "0");
}

// --- Formatting ---------------------------------------------------------

export function fmtBytes(bytes, { decimals = 1, base = 1024 } = {}) {
  const b = Math.max(0, Number(bytes || 0));
  if (!Number.isFinite(b) || b === 0) return "0 B";

  const units = (base === 1000)
    ? ["B", "KB", "MB", "GB", "TB"]
    : ["B", "KiB", "MiB", "GiB", "TiB"];

  let v = b;
  let i = 0;
  while (v >= base && i < units.length - 1) { v /= base; i++; }

  if (i === 0) return `${Math.round(v)} ${units[i]}`;
  const d = Math.max(0, decimals | 0);
  const s = (v >= 10 || d === 0) ? v.toFixed(d) : v.toFixed(Math.max(d, 2));
  return `${s} ${units[i]}`;
}

export function fmtTimeMs(ms) {
  const s = Math.max(0, Math.floor((Number(ms) || 0) / 1000));
  const mm = String(Math.floor(s / 60)).padStart(2, "0");
  const ss = String(s % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}
