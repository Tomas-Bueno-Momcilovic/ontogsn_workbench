# Table Pane

Simple results viewer for SPARQL SELECT queries. Renders query bindings as an HTML table and supports quick actions (e.g., `Nodes` / `Relations`) via buttons.

![Screenshot of the Table pane: the buttons "Nodes" and "Relations", and a table with one row for each element of the store.](image.png)

## What it does
- Loads a SPARQL query file and runs it through the query facade (`queries.runPath`)
- Converts bindings to display-friendly values
- Renders results as a table (or `No results.` / error message)
- Runs the query again after a change of the store (`store:changed`). A hidden table waits for its next `resume`

## Usage
- Click any element with `data-table-query` to run that query. The template has two buttons: "Nodes" runs `read_all_nodes.sparql`, and "Relations" runs `read_all_relations.sparql`
- A tab can name a query in `params.query` of its entry in `PANES`. The pane receives it as `payload.query` and runs it when the tab opens

## Exports
- Pane lifecycle: `mount`, `resume`, `suspend`, `unmount`
