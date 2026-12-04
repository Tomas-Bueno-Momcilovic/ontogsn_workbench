# Graph Pane

Interactive SVG renderer for OntoGSN/GSN graphs (DAG) using D3. Visualizes `supportedBy`, `inContextOf`, and `challenges` relations with pan/zoom, overlays, and rule-driven highlights.

![alt text](image.png)

## Features
- Renders nodes + edges from SPARQL `S/P/O` bindings
- Toolbar check boxes for context/defeaters + overlay classes (valid/invalid/not true/in doubt/defeated/undeveloped/artefacts/rules)
- Rule check boxes run one or more SPARQL queries. An OntoGSN rule (`RL-GSN-*.rq`) is an update, and the read query after it marks each element that has the flag of the rule. The store keeps the result of the rule until the page loads again
- Each check box that is on reads its marks from the store again after each render
- Modules control to filter visualization per module
- Legend box for the node and link kinds, which the user can close
- The view takes the size of the pane and fits again when the size changes

## Events
Emits:
- `gsn:nodeClick`, `gsn:nodeDblClick`
- `gsn:contextClick`, `gsn:defeaterClick`
Listens:
- `right:tab` (re-render with requested query)
- `graph:highlight` / `graph:clearHighlights`. A highlight with `show: true` opens the whole graph if an element is not in the module on the page.

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root })`
- `resume()`
- `suspend()`
- `unmount()`
