export const HTML = new URL("./graph.html", import.meta.url);
export const CSS = new URL("./graph.css", import.meta.url);

export const NODE_H = 26;

// The lowest height in pixels for the graph above the legend and the module buttons.
// With less, the fit uses the full height of the canvas, and the legend starts closed.
export const MIN_GRAPH_H = 160;

export const LAYOUT = {
  dx: 200,
  dy: 80,

  ctxOffsetX: 80,
  ctxOffsetY: 50,

  defOffsetX: 80,
  defOffsetY: 50,
};

export const DEFAULT_GRAPH_RENDER_OPTS = {
  label: (x) => x,

  supportedBy: [
    "supported by",
    "gsn:supportedBy",
    "https://w3id.org/OntoGSN/ontology#supportedBy",
  ],

  contextOf: [
    "in context of",
    "gsn:inContextOf",
    "https://w3id.org/OntoGSN/ontology#inContextOf",
  ],

  challenges: [
    "challenges",
    "gsn:challenges",
    "https://w3id.org/OntoGSN/ontology#challenges",
  ],
};