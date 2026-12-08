# Graph Pane

Interactive SVG renderer for OntoGSN/GSN graphs (DAG) using D3. Visualizes `supportedBy`, `inContextOf`, and `challenges` relations with pan/zoom, overlays, and rule-driven highlights.

![Screenshot of the Graph pane: the rows "Show" and "Rules" with check boxes, the GSN graph of the car case with the goal G1.2 in doubt and defeated by the challenge D1.2, the legend and the module buttons.](image.png)

## Features
- Renders nodes + edges from SPARQL `S/P/O` bindings
- Draws each element with no relation in one row below the graph. The graph queries give such an element as a row with no `?p`
- Draws a challenge next to its target. The target can be a main element (the challenge is to the left), a context (above it), another challenge (to the left of it), or a `gsn:Relationship` (next to the middle of the link between `rdf:subject` and `rdf:object`). A challenge whose target is not in the view is not drawn
- Toolbar check boxes for context/defeaters + overlay classes (valid/invalid/not true/in doubt/defeated/undeveloped/artefacts/rules)
- Rule check boxes run one or more SPARQL queries. An OntoGSN rule (`RL-GSN-*.rq`) is an update, and the read query after it marks each element that has the flag of the rule. The store keeps the result of the rule until the page loads again
- Each check box that is on reads its marks from the store again after each render
- The button "Reset data" at the end of the Rules row loads the datasets again (`queries.reset()`), because a rule has no inverse. The rule check boxes then go off
- Modules control to filter visualization per module
- Legend box for the node and link kinds, which the user can close. In a low pane, the legend starts closed: the graph above the open legend has less than `MIN_GRAPH_H` (160 px, `graph.config.js`)
- The view takes the size of the pane and fits again when the size changes

## Events
Emits:
- `graph:nodeDblClick` with `{ iri, label, kind, typeIri }`
- `graph:contextClick`, `graph:defeaterClick` with `{ iri, label }`
- The event that a rule check box names in `data-event`, with `{ active }`. The rule "Overloaded car" names `car:overloadChanged`

Listens:
- `right:tab` (re-render with requested query)
- `graph:highlight` with `{ iris, cls, replace, show }`. A highlight with `show: true` opens the whole graph if an element is not in the module on the page.
- `store:changed`

The catalog of all events is `EVENTS` in `core/events.js`.

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root })`
- `resume()`
- `suspend()`
- `unmount()`
