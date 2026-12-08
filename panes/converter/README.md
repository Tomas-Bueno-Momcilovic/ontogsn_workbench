# Converter Pane

Client-side `AXML → Turtle` converter for ASCE/GSN exports. Converts a selected `.axml/.xml` file into a Turtle ABox (instance data) and lets you download the generated `.ttl`.

![Screenshot of the Converter pane: a file field with the file kettle.axml, the buttons "Convert", "Download TTL" and "Load into the store", and the log line "Conversion succeeded".](image.png)

## Features
- Parses ASCE `Node` and `Link` elements into `asce:Node` / `asce:Link` individuals
- Extracts `userId`, `type`, and `userTitle` (or fallback text)
- Materializes direct edges:
  - type `1` → `gsn:supportedBy`
  - type `2` → `gsn:inContextOf`
- Optional `baseIri` override via pane payload
- An example input is `data/examples/kettle.axml`
- "Download TTL" saves the result as a file
- "Load into the store" adds the result to the store with `queries.load(...)`. The graph pane then shows the converted elements in the view "All", and the table pane lists their triples

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, queries, payload })`
- `resume()`
- `suspend()`
- `unmount()`
