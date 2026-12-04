# Graph Pane

Interactive SVG renderer for OntoGSN/GSN graphs (DAG) using D3. Visualizes `supportedBy`, `inContextOf`, and `challenges` relations with pan/zoom, overlays, and rule-driven highlights.

![alt text](image.png)

## Features
- Renders nodes + edges from SPARQL `S/P/O` bindings
- Toolbar check boxes for context/defeaters + overlay classes (valid/invalid/undeveloped/artefacts/rules)
- Rule checkboxes run one or multiple SPARQL queries to highlight effects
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
