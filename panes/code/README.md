# Code Pane

Displays the source-code artefact linked to a selected OntoGSN Solution node.

![Screenshot of the Code pane: the status line "Loaded (python)" and a Python file with syntax highlighting.](image.png)

## How it works
- Runs SPARQL query: `data/queries/read_solutionWithCode.sparql`
- Reads the path, the language and the function for a Solution IRI. The solution refers (`gsn:refersTo`) to a `gsnaug:ArtefactPart` of a code file (`schema:SoftwareSourceCode`)
- Fetches the referenced file from `data/` and renders it with syntax highlighting. The pane loads highlight.js from `vendor/` when it opens

## Interaction
- Default fallback IRI: `...#Sn11`
- Reacts to selection events:
  - bus event: `checklist:select` (expects `{ detail: { iri } }`)
- Shows status + error messages inline

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, bus, queries, payload })`
- `resume()` (reload current selection)
- `suspend()`
- `unmount()`
