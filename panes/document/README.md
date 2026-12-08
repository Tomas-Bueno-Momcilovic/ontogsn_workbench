# Document Pane

Markdown document viewer with safe rendering and cross-pane highlighting. Loads docs either via SPARQL query results or direct paths, renders with `marked` + `DOMPurify`, and supports interactive ontology entity references.

![Screenshot of the Document pane: the report of the car example, with a tooltip that shows the name, the identifier, the type and the IRI of the roof rack.](image.png)

## Features
- Open docs via bus event: `doc:open` (by `{ path }` or `{ queryPath, varHint }`)
- Highlight API via bus event: `doc:highlight` (selector / tag / headingId / text)
- Entity links: markdown links starting with `$Tag` render as clickable buttons. A click shows a tooltip from KG query `data/queries/read_documentEntity.sparql`, with the name, the identifier, the statement, the type and the IRI of the entity
- Marked passages: a comment pair `<!-- dl:start key -->` and `<!-- dl:end key -->`, or an empty link `[](#p:key)` or `[](#s:key)`, gives a passage its key. A double-click on a passage marks its element in the graph
- Two tabs open this pane. "Welcome" opens the document of `read_welcomeDoc.sparql`, and "Document" opens the document of `read_document.sparql`
- Emits: `doc:loaded`, `doc:hitDblClick`
- Listens: `left:tab`, `doc:open`, `doc:highlight`

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, queries })`
- `resume()`
- `suspend()`
- `unmount()`
