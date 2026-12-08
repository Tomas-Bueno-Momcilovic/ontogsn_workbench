# Editor Pane

Form for the write queries of OntoGSN. The user selects an action, fills the fields, and the pane runs the query as a SPARQL update on the local store.

![Screenshot of the Editor pane: the action "Add a goal below an element", three filled fields, the button "Run SPARQL UPDATE" and the closed preview of the query.](image.png)

## How it works
- Each option of the action list in `editor.html` names one query file in `data-query`. The files are copies of OntoGSN write queries (`data/queries/WQ-GSN-*.rq`)
- A write query of OntoGSN holds its parameters in its first `VALUES` block, with one row of example values. The pane makes one field for each variable of the block. The example value is the placeholder of the field
- A string value goes into the query as an escaped literal. A name such as `gsn:Goal` must have the form of a prefixed name or an IRI
- On "Run", the pane writes the row of the `VALUES` block from the fields, shows the query in the preview, and runs it with `queries.update(...)`
- The status line gives the number of triples that the update added and removed. An OntoGSN query finds an element by its `schema:identifier`. If no element has the identifier, the store does not change
- The query facade emits `store:changed` after the update, so the graph, table, layers and checklist panes refresh

To add an action, copy the OntoGSN query to `data/queries/` and add one option to `editor.html`. No change to the JavaScript is necessary.

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, queries })`
- `resume()`
- `suspend()`
- `unmount()`
