# Architecture

This file describes the approach, the style and the structure of the Workbench. Read it before you add a pane or change the core.

The Workbench is a static web application. The browser loads ES modules directly through an import map, and no build step exists. A small core loads each pane as a plugin. Queries, data and most wiring live in files, so the code holds little knowledge about GSN (Goal Structuring Notation).

## Layers

| Layer | Where | Role |
|---|---|---|
| Shell | `index.html` | Import map, application bar, and two slots with a divider between them. Each slot holds an empty tab strip and an empty pane host. |
| Configuration | `assets/core/app.config.js` | The name of the instance, and one entry for each tab. PaneManager builds the tab buttons and the pane root elements from it. |
| Core | `assets/core/` | Boot, PaneManager, layout, event bus, query facade, helpers, theme, OpenRouter client. |
| RDF | `assets/core/rdf/` | Paths and datasets, Oxigraph store, query service, SPARQL helpers. |
| Panes | `assets/panes/<name>/` | One plugin per folder. The left slot holds tools and text. The right slot holds visual views. |
| Bridges | `assets/bridges/<a>_<b>/` | Logic that links two panes, so that a pane does not import another pane. |
| Data | `assets/data/` | Ontologies, queries, documents, pictures. |
| Vendor | `assets/vendor/` | Third-party libraries as files. |
| Showcase | `showcase/` | A page with recordings of seven panes. |

A module imports the code of another layer through an alias of the import map: `@core/`, `@rdf/`, `@panes/`, `@bridges/`, `@vendor/`. No module imports through a relative path that leaves its own folder.

## Pane life cycle

PaneManager (`assets/core/panes.js`) calls the functions that a pane module exports. Only `mount` is necessary.

| Function | When PaneManager calls it | What the pane does |
|---|---|---|
| `mount` | The first time that the tab of the pane opens. | It loads its template, attaches its listeners and draws one time. It can return a cleanup function. |
| `resume` | Each later time that the tab opens. | It draws again if the data changed. If not, it fits its view to the element. |
| `suspend` | When the user leaves the pane. | It stops work that needs a visible pane. |
| `unmount` | After `suspend`, if the pane has `cache: false` and `mount` returned no cleanup function. | It removes its listeners and its view. |

Each function receives one object with `root`, `bus`, `panes`, `queries`, `slot`, `paneId` and `payload`. The object `queries` is the query facade. The payload holds the parameters of the tab button.

A pane stays in the page after the user leaves it, and PaneManager hides its root element. A pane with `cache: false` is removed instead. The graph pane is the one pane with `cache: false`.

The layout module (`assets/core/layout.js`) uses the same life cycle. When one slot takes the full size, `panes.suspendSlot` leaves the pane of the other slot, as a tab change does. When the two slots show again, `panes.resumeSlot` opens the active tab of that slot again.

## Conventions

| Topic | Convention | Example |
|---|---|---|
| Registration | A new pane needs its folder and one entry in `PANES`: `id`, `slot`, `label`, `pane`, `module`, and optional `cache`, `active`, `icon`, `rootClass` and `params`. `panes.build(PANES)` makes the button and the root and registers the pane. The import of the module is lazy. | `assets/core/app.config.js` |
| Paths | Code and HTML name a file through an alias of the import map: `@data/queries/read_graph.sparql`. `resolvePath` in `assets/core/utils.js` gives the URL, and `fetchText` calls it. A path in the store has no alias and is relative to the data folder: `report.md`. | `assets/core/rdf/config.js`, `assets/panes/graph/graph.html` |
| Tabs | PaneManager builds a `button.tab` with the element id `tab-<id>` inside the `[data-tab-group]` element of its slot. The button names the pane in `data-pane`. It passes the `params` of its entry in `data-view`, `data-query`, `data-module`, `data-doc-query` and `data-doc-var`. A tab that shows only an icon has the class `tab-icon` and gives its name in `data-label`. | `index.html` |
| Opening a tab | `panes.activate(id)` opens the tab with this id of `PANES`. The promise resolves after the pane is mounted, so the pane hears the event that the caller emits next. A pane finds its own tab events with `detail.paneId === root.id`. | `assets/bridges/graph_document/bridge_graph_document.js` |
| Layout | The layout module sets two values on `#shell`, and the style sheet does the rest. The variable `--split` is the share of the left slot, from 0 to 1. The attribute `data-max` names the slot at full size. A button with `data-layout-max` switches the full size. The browser stores the share as `ontogsn.layout.split`. | `assets/core/layout.js`, `assets/core/app.css` |
| Size | A view takes the size of its root element. It has no fixed height in pixels. It fits again from a `ResizeObserver` on that element, not from the `resize` event of the window. | `assets/panes/graph/graph.app.js` |
| Pane files | `name.js`, `name.html`, `name.css`, `README.md` and one picture. | `assets/panes/editor/` |
| Larger panes | One file per role, with a dot suffix: `.app`, `.model`, `.view`, `.renderer`, `.config`, `.state`, `.actions`. | `assets/panes/graph/` |
| Template | `new URL("./x.html", import.meta.url)`, then `mountTemplate(root, { templateUrl, cssUrl })`. | `assets/panes/model/model.controller.js` |
| Communication | Panes talk through the event bus. Event names have the form `namespace:event`. | `left:tab`, `doc:loaded` |
| Queries | One SPARQL file per query. The file name starts with a verb: `read_`, `visualize_`, `rule_`, `propagate_`, `write_`, `delete_`, `update_`, `list_`, `create_`. | `assets/data/queries/` |
| Query parameters | A query template names a parameter as `{{NAME}}`. Some templates use `__NAME__`. The pane escapes each value with `sparqlIri` or `turtleEscapeLiteral` before it fills the template. | `assets/panes/editor/editor.js` |
| Running a query | A pane takes the query facade from the parameter `queries` of `mount`. It does not import the facade and it does not call the store. `runPath` runs a file, `runText` runs text, `selectBindings` gives the RDF terms, and `update` runs one update or a list of updates. | `assets/core/queries.js`, `assets/panes/checklist/checklist.js` |
| Data change | The facade emits `store:changed` after each update. A pane that shows store data listens. It draws again if it is visible, or on its next `resume`. | `assets/panes/table/table.js` |
| Wiring in HTML | Attributes name the query and its effect: `data-query`, `data-queries`, `data-class`, `data-delete-query`, `data-state-query`, `data-event`. | `assets/panes/graph/graph.html` |
| State | The store is the source of truth. A pane reads its state from the store when it mounts. | The overload rule in the graph pane and in the model pane |
| Cleanup | `_unsubs` arrays, an `AbortController` for DOM listeners, sequence counters against late results. | `assets/core/panes.js` |
| View controller | A view returns an object with `fit` and `destroy`, plus its own methods. | `assets/panes/graph/graph.renderer.js` |
| Theme | Colors are CSS variables, and `html[data-theme="dark"]` sets the dark values. A pane uses the variables, not a fixed color. The page colors are in the core style sheet. A pane style sheet defines only the colors of its own notation, for example the GSN node colors. | `assets/core/app.css`, `assets/panes/graph/graph.css` |
| Code format | 2 spaces, double quotes, semicolons, `// --- section ---` dividers, `_name` for private module state. | All files |
| Commit message | `<Area>: <what changed>` in plain English. | "Graph pane: take the state of the overload rule from the store" |

## Rules

| Rule | Reason |
|---|---|
| No build step and no framework. | The Workbench runs from any static server, and the Playground is a file copy. |
| A pane does not import another pane. Shared logic goes to core or to a bridge. | A pane can be left out, as the Playground does with four panes. |
| Domain knowledge goes into a query file or a data attribute, not into JavaScript. | A change in OntoGSN then needs a query edit only. |
| A query does not depend on a comment. | The Playground sync removes SPARQL comments. |
| No file or folder name starts with `_`, `.` or `#`. | Jekyll does not publish such names in the Playground. |
| The commit that adds a library records its source, its version and its license. | The Workbench has the Apache 2.0 license and holds the library files. |

## Tests

| Test | Command | What it does |
|---|---|---|
| Query test | `python tests/query_check.py` | It loads the datasets of `assets/core/rdf/config.js` into Oxigraph, runs each file in `assets/data/queries/`, and compares the counts with `tests/query_counts.json`. A read query gives a number of rows. An update gives the numbers of added and removed triples. |

The record `tests/query_counts.json` also holds the test value for each parameter of a query template. After a change of the data or of a query, read the difference. If the new count is correct, run the script with `--update` and commit the record. The script needs `pip install pyoxigraph`.

## The Playground copy

The OntoGSN repository holds a filtered copy of the Workbench in `docs/playground/`. The script `development/dev_tools/playground_sync.py` in that repository makes the copy. It replaces the ontology with the ontology of the OntoGSN release, and it leaves out the audio, video, image and terminal panes.

The Playground has its own versions of `index.html`, `assets/core/boot.js` and `assets/data/welcome.md`. A change to one of these three files here needs a manual merge there. The welcome text here names the Workbench, and the Playground version names the Playground.

The copied core files read the shell of the page. The Playground version of `index.html` must keep `#shell`, `#shellDivider`, `data-slot`, `data-tab-group` and `data-layout-max`. The Playground version of `boot.js` must call `initLayout()`.

## Legacy

These parts are older than the conventions. Do not copy them into new code.

| Part | Where | Use this instead |
|---|---|---|
| The folder `assets/` holds all code and data. It was a temporary choice. | Repository root | The import map aliases. Only `index.html` names `assets/`. |
