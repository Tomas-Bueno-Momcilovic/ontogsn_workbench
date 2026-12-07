// Checks the data of the Audit pane and the view that draws it. No browser is necessary:
// the first half of panes/audit/audit.app.js has no DOM.
//
//   node tests/audit_check.mjs
//
// The script needs node 22.7 or later, which reads a .js file with imports as a module.
// Node has no import map, so the import of the view is a relative path.
//
//   1. The model. Each edge names an element, the support graph has no cycle, each
//      element is reachable from the root, and a parent is not greener than its children.
//   2. The layout. Each element is drawn, no two elements overlap, and each edge joins
//      two drawn elements.
//   3. The rules of the view. The two views exist, the template is complete, the actions
//      that need a server are off, and the text of the data is escaped.

import { readFileSync } from "node:fs";

import { ACView as V } from "../panes/audit/audit.app.js";

const CASE_FILE = new URL("../data/examples/rsc_assurance_case.json", import.meta.url);

let pass = 0;
let fail = 0;

function ok(cond, label) {
  if (cond) { pass++; return; }
  fail++;
  console.error(`FAIL  ${label}`);
}

function eq(got, want, label) {
  if (got === want) { pass++; return; }
  fail++;
  console.error(`FAIL  ${label}\n      got ${JSON.stringify(got)}, want ${JSON.stringify(want)}`);
}

function has(html, needle, label) {
  if (String(html).includes(needle)) { pass++; return; }
  fail++;
  console.error(`FAIL  ${label}\n      the output does not contain: ${needle}`);
}

const EX = V.exampleOf(JSON.parse(readFileSync(CASE_FILE, "utf8")));
ok(EX && EX.nodes && EX.root, "the data file holds a case");
if (!EX || !EX.nodes || !EX.root) {
  console.error("The test cannot continue.");
  process.exit(1);
}

// The state of the map at the start: each branch open, no box, no filter.
const open = { collapsed: V.defaultCollapsed(), boxed: new Set(), filter: "all", query: "" };

// --- 1. the model ---

function checkModel(M, name) {
  const ids = Object.keys(M.nodes);
  const N = id => M.nodes[id];

  let dangling = 0;
  for (const id of ids) {
    const n = N(id);
    for (const key of ["children", "ctx", "defeaters", "challenges", "challenged_by", "also_under"]) {
      for (const target of n[key] || []) if (!M.nodes[target]) dangling++;
    }
    if (n.parent && !M.nodes[n.parent]) dangling++;
  }
  eq(dangling, 0, `${name}: each edge names an element`);

  // A module is a boundary and not a node of the tree, so the walk does not visit it.
  const seen = new Set();
  let cycles = 0;
  (function walk(id, stack) {
    if (stack.has(id)) { cycles++; return; }
    seen.add(id);
    const next = new Set(stack);
    next.add(id);
    for (const e of V.outEdges(M, id)) walk(e.to, next);
  })(M.root, new Set());
  eq(cycles, 0, `${name}: the support graph has no cycle`);

  const stray = ids.filter(id => !seen.has(id) && N(id).kind !== "module");
  eq(stray.length, 0, `${name}: each element is reachable from ${M.root} (stray: ${stray.slice(0, 5)})`);

  // A goal is not greener than a child that has a verdict.
  const RANK = { sat: 0, notsat: 1 };
  let greener = 0;
  for (const id of ids) {
    const n = N(id);
    if (n.kind !== "goal" && n.kind !== "strategy") continue;
    for (const c of (n.children || []).map(N)) {
      if (c.kind !== "goal" || RANK[c.status] === undefined) continue;
      if (RANK[n.status] !== undefined && RANK[n.status] < RANK[c.status]) greener++;
    }
  }
  eq(greener, 0, `${name}: no parent is greener than a child with a verdict`);

  // A defeater challenges something, and its target lists it. Doubt comes from a live
  // challenge or from a challenged link.
  const defeaters = ids.filter(id => N(id).kind === "defeater");
  eq(defeaters.filter(d => !(N(d).challenges || []).length && !(N(d).challenges_links || []).length).length, 0,
    `${name}: each of the ${defeaters.length} defeaters challenges something`);
  eq(defeaters.filter(d => !(N(d).challenges || []).every(t => (N(t).defeaters || []).includes(d))).length, 0,
    `${name}: each challenged element lists its defeater`);

  const live = c => N(c) && (
    (N(c).kind === "defeater" && !N(c).uninstantiated && !N(c).cleared) ||
    (N(c).kind !== "defeater" && N(c).status === "sat")
  );
  const unexplained = ids.filter(id =>
    N(id).in_doubt && !(N(id).links_in_doubt || []).length && !(N(id).challenged_by || []).some(live));
  eq(unexplained.length, 0, `${name}: doubt comes only from a live challenge (${unexplained.slice(0, 5)})`);

  eq(ids.filter(id => !N(id).module).length, 0, `${name}: each element names its module`);

  const goals = ids.filter(id => N(id).kind === "goal").length;
  eq(Object.values(M.meta.totals).reduce((a, b) => a + b, 0), goals,
    `${name}: the totals count each goal one time`);

  // A goal with a true solution and a solution with no verdict is not satisfied.
  const openGoal = ids.find(id =>
    (N(id).open_evidence || []).length && (N(id).children || []).some(k => N(k).status === "sat"));
  if (openGoal) {
    ok(N(openGoal).status !== "sat", `${name}: a goal with a solution that has no verdict is not satisfied (${openGoal})`);
    has(V.detailHtml(M, openGoal), "Not yet judged", `${name}: the detail of that goal names the solution`);
  }
}

// --- 2. the layout ---

// Two dots overlap when they are in one column and closer than the width of a dot.
// A badge is on the corner of its target, so the count leaves it out.
function columnOverlaps(view) {
  const columns = {};
  for (const i of view.instances) {
    if (i.badge) continue;
    (columns[Math.round(i.cx)] ??= []).push(i);
  }

  let n = 0;
  for (const list of Object.values(columns)) {
    list.sort((a, b) => a.cy - b.cy);
    for (let k = 1; k < list.length; k++) {
      if (list[k].cy - list[k - 1].cy < 2 * V.DOT_R) n++;
    }
  }
  return n;
}

function checkLayout(M, name) {
  const ids = Object.keys(M.nodes);
  const map = V.layout(M, open);
  // The map draws a defeater as a closed badge. The Defeaters view draws what is below it.
  const focus = V.layout(M, { ...open, view: "defeaters" });

  const drawn = ids.filter(id => M.nodes[id].kind !== "module");
  eq(new Set(map.instances.concat(focus.instances).map(i => i.id)).size, drawn.length,
    `${name}: each element is drawn, in the map or in the Defeaters view (${drawn.length})`);
  eq(columnOverlaps(map) + columnOverlaps(focus), 0, `${name}: no two elements of a column overlap`);
  eq(map.edges.concat(focus.edges).filter(e => !e.a || !e.b).length, 0,
    `${name}: each edge joins two drawn elements`);

  // Each challenge shows in the map as a badge of the challenger on each copy of its target.
  let lost = 0;
  for (const target of map.instances) {
    if (target.badge) continue;
    for (const c of V.challengersOf(M, target.id)) {
      const badge = map.instances.some(b => b.badge && b.id === c.by && b.parentKey === target.key);
      if (!badge) lost++;
    }
  }
  eq(lost, 0, `${name}: each challenge is a badge on its target`);
  eq(focus.edges.filter(e => e.copy).length, V.crossChallenges(M).length,
    `${name}: the Defeaters view draws each answer from the argument as a copy`);

  const firstChild = (M.nodes[M.root].children || [])[0];
  if (firstChild) {
    const branch = M.root + "/" + firstChild;
    const min = V.layout(M, { ...open, collapsed: new Set([branch]) });
    ok(min.instances.length < map.instances.length && min.byKey[branch]?.collapsed && columnOverlaps(min) === 0,
      `${name}: a closed branch hides its elements, keeps its handle and overlaps nothing`);
  }
}

checkModel(EX, "example");
checkLayout(EX, "example");

// --- 3. the rules of the view ---

eq(Object.keys(V.MODES).join(","), "template,example", "the pane has the views Template and Example");
eq(V.DEFAULT_MODE, "example", "the pane opens with the view Example");

// The Template view draws the pattern that the example is an instance of.
const PAT = V.patternOf(EX);
ok(PAT && PAT.nodes && PAT.root, "the data file holds the pattern of the example");
if (PAT) {
  const state = { ...open, hide: V.MODES.template };
  const views = V.layout(PAT, state).instances
    .concat(V.layout(PAT, { ...state, view: "defeaters" }).instances);
  const drawn = new Set(views.map(i => i.node.id));
  eq(Object.keys(PAT.nodes).filter(id => !drawn.has(id)).length, 0,
    "the Template view draws each element of the pattern, in the map or in the Defeaters view");
}

// The actions that need a server are off: the Workbench is a static page.
const mechanisms = Object.values(EX.nodes).filter(n => n.kind === "mechanism" && n.mechanism);
ok(mechanisms.length > 0, "the example has mechanisms");
eq(mechanisms.filter(n => V.detailHtml(EX, n.id).includes("data-runmech")).length, 0,
  'no mechanism offers "Run now"');
ok(!V.summaryHtml(EX, {}).includes("audit-ex-recheck"), 'the glance does not offer "Re-run the checks"');
has(V.summaryHtml(EX, { canRecheck: true }), "audit-ex-recheck", "the glance offers it when the pane has the service");

// The text of the data is escaped, and an unknown id gives the empty detail panel.
const hostile = {
  ...EX,
  nodes: { ...EX.nodes, X: { id: "X", kind: "goal", statement: "<script>x</script>", children: [], ctx: [] } },
};
ok(!/<script/i.test(V.detailHtml(hostile, "X")), "the detail panel escapes the text of the data");
has(V.detailHtml(EX, "no-such-element"), "Pick an element", "an unknown id gives the empty detail panel");

console.log(`${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
