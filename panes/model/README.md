# Model Pane

Interactive 3D “car demo” pane (Three.js) used to showcase ontology-driven UI behavior in OntoGSN. Renders a clickable car model, syncs roof-load toggles with SPARQL updates, and highlights overloaded parts based on rule propagation.

![Screenshot of the Model pane: the car in 3D with a box and luggage on its roof, the overloaded parts in red, a red warning bar, and a roof load of 70 kg out of 50 kg.](image.png)

## Features
- Three.js orthographic scene + OrbitControls
- Click parts to show label + IRI
- Toggle roof `Box` / `Luggage` → runs SPARQL UPDATEs
- Overload rule integration via `car:overloadChanged` (warning bar + part highlighting)
- Reads live load weights (current / max) from the RDF store
- Takes the colors of the scene from the theme, and draws again after a theme change (`ontogsn:theme` on `window`)

## Data & queries
- Car parts, with shape, pose and style: `read_carParts.sparql`. The store holds `data/ontologies/car.ttl`, and the pane does not read the file.
- Updates: `update_box_on/off.sparql`, `update_luggage_on/off.sparql`
- Rules: `propagate_overloadedCar.sparql`
- Metrics: `read_carLoadWeight.sparql`

## Exports
- Pane lifecycle: `mount`, `resume`, `suspend`, `unmount`
- Renderer: `renderModelView({ mount, queries })`
