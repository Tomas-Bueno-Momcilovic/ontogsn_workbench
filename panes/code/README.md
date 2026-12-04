# Code Pane

Displays the source-code artefact linked to a selected OntoGSN Solution node.

![alt text](image.png)

## How it works
- Runs SPARQL query: `data/queries/read_solutionWithCode.sparql`
- Reads the path, the language and the function for a Solution IRI. The solution refers (`gsn:refersTo`) to a `gsnaug:ArtefactPart` of a code file (`schema:SoftwareSourceCode`)
- Fetches the referenced file from `data/` and renders it with syntax highlighting

## Interaction
- Default fallback IRI: `...#Sn11`
- Reacts to selection events:
  - bus event: `checklist:select` (expects `{ detail: { iri } }`)
- Shows status + error messages inline

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, bus, payload })`
- `resume()` (reload current selection)
- `suspend()`
- `unmount()`
