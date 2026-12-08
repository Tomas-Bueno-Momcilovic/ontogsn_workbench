# Layers Pane

Swimlane-style view of a GSN graph, grouping nodes into ontology-defined “layers” (lanes). Uses D3 to render the same supportedBy structure as the Graph pane, but arranged per layer for easier comparison.

![Screenshot of the Layers pane: five lanes for the layers of the defence-in-depth model and one lane "Unassigned", with the goals, strategies and solutions of the argument in the lanes.](image.png)

## How it works
- Fetches graph structure from `data/queries/visualize_graph.sparql`
- Fetches layer memberships from `data/queries/visualize_layers.sparql`
- Places nodes into one or more lanes via `assignLayers()` (extra placements become “ghost” nodes)

## UI
- Zoom/pan like the Graph pane
- Toggle `Show unassigned` (persisted in localStorage key `ontogsn.layers.show_unassigned`)
- Optional “Unassigned” lane when a node has no layer membership
- Draws again after a change of the store (`store:changed`). The pane emits no event

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, queries, payload })`
- `resume({ root, payload })`
- `suspend()`
- `unmount()`
