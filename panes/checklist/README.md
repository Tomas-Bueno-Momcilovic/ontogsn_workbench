# Checklist Pane

A lightweight checklist view for OntoGSN goals/solutions, backed by SPARQL queries. It supports filtering, hierarchical expand/collapse, tri-state checkboxes, and persisting "done" status back into the RDF store.

![Screenshot of the Checklist pane: a filter field, a progress bar with the line "7 / 20 leaves done", and the goals and solutions of the car case as nested rows with check boxes.](image.png)

## What it does
- Loads goals/solutions from SPARQL (including parent relationships)
- Renders a nested list with indentation + expand/collapse toggles
- Tri-state checkboxes (checked / indeterminate / unchecked) based on child completion
- A progress bar and a line with the numbers: the leaves that are done, and the nodes whose leaves are all done
- Clicking a row emits a selection event for cross-pane navigation. The code pane shows the code file of a selected solution
- Stores collapsed state in `localStorage` (`ontogsn.checklist.collapsed`)
- Updates completion via SPARQL UPDATE (writes `wb:done`, a boolean in the Workbench namespace `https://w3id.org/OntoGSN/workbench#`)

## Controls
- **Filter**: text search across id, module, statement, IRI, supportedBy
- **Refresh**: re-runs SPARQL queries and re-renders
- **Clear**: sets all nodes to done=false in the store

## Events
- Emits `checklist:select` with `{ iri }` on the event bus. The code pane listens
- Listens: `store:changed`. The list loads again after an update of another pane

## Data dependencies
Files expected under `data/queries/`:
- `read_goalsForChecklist.sparql`
- `read_goalParentsForChecklist.sparql`
- `update_doneForChecklist.sparql`

## Pane lifecycle
Exports the standard PaneManager hooks:
- `mount({ root, bus, queries })`
- `resume()` (refresh on focus)
- `suspend()`
- `unmount()`
