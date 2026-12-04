const RX_COMMENT = /^#[^\r\n]*/;
const RX_PREFIX  = /^PREFIX\s+[^\s:<]*:\s*<[^>]*>/i;
const RX_BASE    = /^BASE\s*<[^>]*>/i;

// The first word after the comments and the PREFIX and BASE declarations.
// A declaration and the operation can be on one line.
function getFirstKeyword(queryText) {
  let rest = String(queryText ?? "");

  for (;;) {
    rest = rest.trimStart();
    const skip = RX_COMMENT.exec(rest) ?? RX_PREFIX.exec(rest) ?? RX_BASE.exec(rest);
    if (!skip) break;
    rest = rest.slice(skip[0].length);
  }

  return (/^[A-Za-z]+/.exec(rest)?.[0] ?? "").toUpperCase();
}

// The words that start a SPARQL update operation.
const UPDATE_KEYWORDS = new Set([
  "INSERT", "DELETE", "WITH", "LOAD", "CREATE", "DROP", "CLEAR", "COPY", "MOVE", "ADD",
]);

export function isUpdateQuery(queryText) {
  return UPDATE_KEYWORDS.has(getFirstKeyword(queryText));
}

function termToDisplay(t) {
  if (!t) return "";
  switch (t.termType) {
    case "NamedNode": return t.value;
    case "BlankNode": return "_:" + t.value;
    case "Literal": {
      const dt = t.datatype?.value;
      const lg = t.language;
      if (lg) return `"${t.value}"@${lg}`;
      if (dt && dt !== "http://www.w3.org/2001/XMLSchema#string") return `"${t.value}"^^${dt}`;
      return t.value;
    }
    default:
      return t.value ?? String(t);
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

export function shortenIri(iriOrLabel) {
  try {
    const u = new URL(iriOrLabel);
    if (u.hash && u.hash.length > 1) return u.hash.slice(1);
    const parts = u.pathname.split("/").filter(Boolean);
    return parts[parts.length - 1] || iriOrLabel;
  } catch {
    return String(iriOrLabel).replace(/^.*[#/]/, "");
  }
}

// --- Terms in query text ---------------------------------------------------

function iriText(value) {
  const s = String(value ?? "").trim();
  if (!s) throw new Error("A query parameter needs an IRI, and the value is empty.");
  if (/[<>"{}|^`\\\s]/.test(s)) throw new Error(`Not a valid IRI for a query: ${s}`);
  return `<${s}>`;
}

// The text between the quotes of a "short" literal, in Turtle and in SPARQL.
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

function literalText(value) {
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  return `"${turtleEscapeLiteral(value ?? "")}"`;
}

// --- Query templates -------------------------------------------------------

// A query template names a parameter as {{NAME}}. The caller gives each value with its
// kind, and the kind decides the escape:
//   asIri(v)       <v>. An empty value or a character that an IRI cannot hold is an error.
//   asIris(list)   the IRIs with a space between them, for a VALUES block.
//   asLiteral(v)   "v" with escapes. A boolean gives true or false, a number its digits.
export const asIri = (value) => ({ kind: "iri", value });
export const asIris = (values) => ({ kind: "iris", value: values });
export const asLiteral = (value) => ({ kind: "literal", value });

function termText(param, name) {
  switch (param?.kind) {
    case "iri": return iriText(param.value);
    case "iris": return Array.from(param.value ?? [], iriText).join(" ");
    case "literal": return literalText(param.value);
    default:
      throw new Error(`fillTemplate: the value of ${name} needs asIri(), asIris() or asLiteral()`);
  }
}

// Replace each {{NAME}} of the template. A parameter with no value is an error.
// A value that the template does not name has no effect.
export function fillTemplate(template, params = {}) {
  return String(template ?? "").replace(/\{\{(\w+)\}\}/g, (whole, name) => {
    if (!(name in params)) throw new Error(`fillTemplate: no value for the parameter ${name}`);
    return termText(params[name], name);
  });
}
