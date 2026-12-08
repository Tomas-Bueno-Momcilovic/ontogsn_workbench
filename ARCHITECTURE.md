# Architecture

This file describes the approach, the style and the structure of the Workbench. Read it before you add a pane or change the core.

The Workbench is a static web application. The browser loads ES modules directly through an import map, and no build step exists. A small core loads each pane as a plugin. Queries, data and most wiring live in files, so the code holds little knowledge about GSN (Goal Structuring Notation).

## Layers

| Layer | Where | Role |
|---|---|---|
| Shell | `index.html` | Import map, application bar, and two slots with a divider between them. Each slot holds an empty tab strip and an empty pane host. |
| Configuration | `core/app.config.js` | The name of the instance, and one entry for each tab. PaneManager builds the tab buttons and the pane root elements from it. |
| Core | `core/` | Boot, PaneManager, layout, event bus, query facade, theme, OpenRouter client. The helpers are in one file for each role: `fetch.js` loads files, `dom.js` works on the page, and `utils.js` holds the general rest. A helper that only one pane uses is in that pane. |
| RDF | `core/rdf/` | Paths and datasets, Oxigraph store, query service, SPARQL helpers. |
| Panes | `panes/<name>/` | One plugin per folder. The left slot holds tools and text. The right slot holds visual views. |
| Bridges | `bridges/<a>_<b>/` | Logic that links two panes, so that a pane does not import another pane. |
| Data | `data/` | `ontologies/`, `queries/`, `documents/` with their pictures, and `examples/` with the code file, the converter input and the assurance case of the Audit pane. |
| Vendor | `vendor/` | Third-party libraries as files, so that the Workbench starts without a network. The import map names D3 as `d3` and Oxigraph as `oxigraph`. Only the audio pane loads a library from a CDN. The record `vendor/VENDOR.json` gives the version, the license, the source and the hash of each library, and the state of the copies from OntoGSN. |
| Images | `images/` | The icon of the page and the three pictures of the README, `interface_*.png`. |
| Tests | `tests/` | The query test with its record, and the test of the Audit pane. |
| Tools | `tools/` | Python tools that a person runs. The page does not load them. `tools/builder/` builds the assurance case of the Audit pane, and it reads shared code and data from a clone of the Assurance Case Hub. |

A module imports the code of another layer through an alias of the import map: `@core/`, `@rdf/`, `@panes/`, `@bridges/`, `@vendor/`, `@data/`. No module imports through a relative path that leaves its own folder. The import map in `index.html` is the one place that names the folders, so a folder can move with one edit.

## Pane life cycle

PaneManager (`core/panes.js`) calls the functions that a pane module exports. Only `mount` is necessary.

| Function | When PaneManager calls it | What the pane does |
|---|---|---|
| `mount` | The first time that the tab of the pane opens. | It loads its template, attaches its listeners and draws one time. It can return a cleanup function. |
| `resume` | Each later time that the tab opens. | It draws again if the data changed. If not, it fits its view to the element. |
| `suspend` | When the user leaves the pane. | It stops work that needs a visible pane. |
| `unmount` | After `suspend`, if the pane has `cache: false` and `mount` returned no cleanup function. | It removes its listeners and its view. |

Each function receives one object with `root`, `bus`, `panes`, `queries`, `slot`, `paneId` and `payload`. The object `queries` is the query facade. The payload holds the parameters of the tab button.

A pane stays in the page after the user leaves it, and PaneManager hides its root element. A pane with `cache: false` is removed instead. The graph pane is the one pane with `cache: false`.

The layout module (`core/layout.js`) uses the same life cycle. When one slot takes the full size, `panes.suspendSlot` leaves the pane of the other slot, as a tab change does. When the two slots show again, `panes.resumeSlot` opens the active tab of that slot again.

## Conventions

| Topic | Convention | Example |
|---|---|---|
| Registration | A new pane needs its folder and one entry in `PANES`: `id`, `slot`, `label`, `pane`, `module`, and optional `cache`, `active`, `icon`, `rootClass` and `params`. `panes.build(PANES)` makes the button and the root and registers the pane. The import of the module is lazy. | `core/app.config.js` |
| Paths | Code and HTML name a file through an alias of the import map: `@data/queries/read_graph.sparql`. `resolvePath` in `core/fetch.js` gives the URL, and `fetchText` calls it. A path in the store has no alias and is relative to the data folder: `documents/report.md`. | `core/rdf/config.js`, `panes/graph/graph.html` |
| Fetch | A call of `fetchText`, `mountTemplate` or `queries.runPath` passes no cache parameters. The flag `APP.dev` sets the one default: with `true`, each request goes to the network. With `false`, the HTTP cache of the browser answers. | `core/app.config.js`, `core/fetch.js` |
| Tabs | PaneManager builds a `button.tab` with the element id `tab-<id>` inside the `[data-tab-group]` element of its slot. The button names the pane in `data-pane`. It passes the `params` of its entry in `data-view`, `data-query`, `data-module`, `data-doc-query` and `data-doc-var`. A tab that shows only an icon has the class `tab-icon` and gives its name in `data-label`. | `index.html` |
| Opening a tab | `panes.activate(id)` opens the tab with this id of `PANES`. The promise resolves after the pane is mounted, so the pane hears the event that the caller emits next. A pane finds its own tab events with `detail.paneId === root.id`. | `bridges/graph_document/bridge_graph_document.js` |
| Layout | The layout module sets two values on `#shell`, and the style sheet does the rest. The variable `--split` is the share of the left slot, from 0 to 1. The attribute `data-max` names the slot at full size. A button with `data-layout-max` switches the full size. The browser stores the share as `ontogsn.layout.split`. | `core/layout.js`, `core/app.css` |
| Full-size pane | A pane that needs the two slots calls `maximize(slot)` in `mount` and in `resume`. In `suspend`, it calls `restore()` if the full size is still its own. A `resume` that follows the full size of the other slot does not take the full size. The user can show the two slots while the pane is open, so the pane also has a layout for the half of the page. | `panes/audit/audit.js` |
| Size | A view takes the size of its root element. It has no fixed height in pixels. It fits again from a `ResizeObserver` on that element, not from the `resize` event of the window. | `panes/graph/graph.app.js` |
| Pane files | `name.js`, `name.html`, `name.css`, `README.md` and the picture `image.png`. | `panes/editor/` |
| Pictures | A picture shows the light theme, the example data and a page that opened with `?reset`. The picture of a pane shows its slot at full size, with the tab strip, in a window of 1000 pixels width. The Audit pane has a window of 1280 pixels width. A picture of the README shows the page in a window of 1440 × 810 pixels. Take the pictures again after a change of the shell or of a pane template. | `panes/graph/image.png`, `images/interface_table_tree.png` |
| Larger panes | One file per role, with a dot suffix: `.app`, `.model`, `.view`, `.renderer`, `.config`, `.state`, `.actions`. | `panes/graph/` |
| Names | The name of a code, template, style or picture file is in lower case, and an underscore joins two words. A dot joins the pane name and the role of a file. A pane root has the id `<name>-root`. A new element id of a pane starts with the pane name. The model pane, the terminal and the shell keep their older ids. A pane module has named exports only, because PaneManager calls `mount`, `resume`, `suspend` and `unmount` by name. | `core/rdf/query_service.js`, `panes/model/model.car_config.js`, `#table-root`, `#converter-log` |
| Template | `new URL("./x.html", import.meta.url)`, then `mountTemplate(root, { templateUrl, cssUrl })`. | `panes/model/model.controller.js` |
| Communication | Panes talk through the event bus. Event names have the form `namespace:event`. The namespace is the owner: the pane or core module that emits a notification, or that receives a command. An element of the store is in the payload key `iri`, and a list of elements in `iris`. The catalog `EVENTS` in `core/events.js` lists each event with its payload, its emitter and its listeners. A new event needs an entry there. With `APP.dev`, the bus warns about a name that is not in the catalog. | `graph:nodeDblClick`, `doc:open` |
| Queries | One SPARQL file per query. The file name starts with a verb: `read_`, `visualize_`, `rule_`, `propagate_`, `write_`, `delete_`, `update_`, `list_`, `create_`. A query of OntoGSN is a copy with its OntoGSN name, which is its ID: `RL-GSN-assumption_invalidation.rq`. | `data/queries/` |
| Query parameters | A query template of the Workbench names a parameter as `{{NAME}}`, with no angle brackets and no quotes around it. The pane fills the template with `fillTemplate`, and gives each value with its kind: `asIri`, `asIris` or `asLiteral`. The kind decides the escape. A parameter with no value is an error. A query of OntoGSN holds its parameters in its first `VALUES` block, and the pane writes the row of that block. | `core/rdf/sparql.js`, `panes/checklist/checklist.js`, `panes/editor/editor.js` |
| Running a query | A pane takes the query facade from the parameter `queries` of `mount`. It does not import the facade and it does not call the store. `runPath` runs a file, `runText` runs text, `selectBindings` gives the RDF terms, `update` runs one update or a list of updates, and `load` adds Turtle text to the store. | `core/queries.js`, `panes/checklist/checklist.js` |
| Data change | The facade emits `store:changed` after each update. The event gives the `source` of the update, which is the path of the query file. A pane that shows store data listens. It draws again if it is visible, or on its next `resume`. A pane can ignore a source that does not change its view: the graph template names such sources in `data-ignore-updates`. | `panes/table/table.js`, `panes/graph/graph.html` |
| Wiring in HTML | Attributes name the query and its effect: `data-query`, `data-queries`, `data-class`, `data-delete-query`, `data-state-query`, `data-event`, `data-ignore-updates`. | `panes/graph/graph.html` |
| Vocabulary | Data uses a term of OntoGSN-Main or of the OntoGSN Augmentation where one exists, then a term of schema.org. A term that only the Workbench needs is in the namespace `https://w3id.org/OntoGSN/workbench#`, with the prefix `wb:`. | `data/ontologies/README.md` |
| Rules | A rule is an update that writes its result into the store. A rule check box in the graph pane runs the update, and then a read query marks each element that has the flag. A rule of OntoGSN is the OntoGSN file, not a copy of its logic. A rule has no inverse: the button "Reset data" calls `queries.reset()`, which loads the datasets again. | `panes/graph/graph.html` |
| State | The store is the source of truth. A pane reads its state from the store when it mounts. | The overload rule in the graph pane and in the model pane |
| Storage | A key in the storage of the browser has the form `ontogsn.<owner>.<key>`. The owner is the pane or the core module that writes the value. The address parameter `?reset` deletes each key but `ontogsn.theme`. | `ontogsn.checklist.collapsed`, `ontogsn.layout.split` |
| Cleanup | `_unsubs` arrays, an `AbortController` for DOM listeners, sequence counters against late results. | `core/panes.js` |
| View controller | A view returns an object with `fit` and `destroy`, plus its own methods. | `panes/graph/graph.renderer.js` |
| Theme | Colors are CSS variables, and `html[data-theme="dark"]` sets the dark values. A pane uses the variables, not a fixed color. The page colors are in the core style sheet. A pane style sheet defines only the colors of its own notation, for example the GSN node colors. | `core/app.css`, `panes/graph/graph.css` |
| Code format | 2 spaces, double quotes, semicolons, `// --- section ---` dividers, `_name` for private module state. The file `.editorconfig` gives the indent, the character set and the end of a file to the editor. | All files |
| Commit message | `<Area>: <what changed>` in plain English. | "Graph pane: take the state of the overload rule from the store" |
| Versions | Semantic versions, from 0.3.0 on. Each version has an entry in `CHANGELOG.md` and a git tag `v<version>`. The entry names the OntoGSN version that the example data and the queries fit. | `v0.3.0`: OntoGSN-Main 1.4.1 |

## Rules

| Rule | Reason |
|---|---|
| No build step and no framework. | The Workbench runs from any static server, and the Playground is a file copy. |
| A pane does not import another pane. Shared logic goes to core or to a bridge. | A pane can be left out, as the Playground does with the terminal pane. |
| Domain knowledge goes into a query file or a data attribute, not into JavaScript. | A change in OntoGSN then needs a query edit only. |
| A query does not depend on a comment. | The Playground sync removes SPARQL comments. |
| No file or folder name starts with `_`, `.` or `#`. | Jekyll does not publish such names in the Playground. |
| The commit that adds or changes a library records its source, its version and its license in `vendor/VENDOR.json` and in `NOTICE`. | The Workbench has the Apache 2.0 license and holds the library files. |

## Tests

| Test | Command | What it does |
|---|---|---|
| Query test | `python tests/query_check.py` | It loads the datasets of `core/rdf/config.js` into Oxigraph, runs each file in `data/queries/`, and compares the counts with `tests/query_counts.json`. A read query gives a number of rows. An update gives the numbers of added and removed triples. |
| Audit test | `node tests/audit_check.mjs` | It reads `data/examples/rsc_assurance_case.json` and imports the half of `panes/audit/audit.app.js` that has no DOM. It checks the model, the layout of the map and the rules of the view. It needs node 22.7 or later. |
| Builder test | `python tools/builder/selftest.py` | It builds a small case in a temporary folder and checks the model, the instantiation and the connections. It then compares the committed build of the example with a new one. It needs a clone of the Assurance Case Hub (`tools/builder/README.md`). |

The record `tests/query_counts.json` also holds the test value for each parameter of a query template, and the row of values for each write query of OntoGSN. After a change of the data or of a query, read the difference. If the new count is correct, run the script with `--update` and commit the record. The script needs `pip install pyoxigraph`.

## The Playground copy

The OntoGSN repository holds a filtered copy of the Workbench in `docs/playground/`. The script `development/dev_tools/playground_sync.py` in that repository makes the copy. It replaces the ontology with the ontology of the OntoGSN release. It leaves out the terminal pane, the picture of each pane and the pictures of the README.

The Playground has its own versions of two files: `core/app.config.js` and `data/documents/welcome.md`. The script does not replace these two files. It reports a change of the Workbench version, and a person then merges the change by hand.

| File | What differs in the Playground |
|---|---|
| `core/app.config.js` | `APP.name` is "Playground". `APP.link` is the link back to the OntoGSN website. `PANES` has no entry for the terminal, audio, video and image panes. `APP.dev` has no value, so the Playground uses the HTTP cache. |
| `data/documents/welcome.md` | The text names the Playground and its ontology version. |

All other files are copies, and this includes `index.html` and `core/boot.js`. A change to the name, the link or the tabs of the page goes into `core/app.config.js`, not into `index.html`. A new entry in `PANES` here needs the same entry there, if the Playground gets the pane.
