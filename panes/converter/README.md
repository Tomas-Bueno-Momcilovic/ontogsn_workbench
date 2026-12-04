# Converter Pane

Client-side `AXML → Turtle` converter for ASCE/GSN exports. Converts a selected `.axml/.xml` file into a Turtle ABox (instance data) and lets you download the generated `.ttl`.

![alt text](image.png)

## Features
- Parses ASCE `Node` and `Link` elements into `asce:Node` / `asce:Link` individuals
- Extracts `userId`, `type`, and `userTitle` (or fallback text)
- Materializes direct edges:
  - type `1` → `gsn:supportedBy`
  - type `2` → `gsn:inContextOf`
- Optional `baseIri` override via pane payload
- "Download TTL" saves the result as a file
- "Load into the store" adds the result to the store with `queries.load(...)`. The graph pane then shows the converted elements in the view "All", and the table pane lists their triples

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, queries, payload })`
- `resume()`
- `suspend()`
- `unmount()`
