# Settings Pane

UI editor for runtime RDF configuration (`rdf/config.js`). Lets you override BASES, PATHS, and DATASETS, store overrides in localStorage, and apply them immediately or on reload.

![Screenshot of the Settings pane: the version line "The store holds OntoGSN-Main 1.4.1.", five buttons, and the fields for the base IRIs and the paths.](image.png)

## What it does
- Edit BASES and PATHS via input fields
- Manage DATASETS load order (enable/disable, add/remove rows)
- Save overrides to `localStorage[RUNTIME_CONFIG_KEY]`
- Export/import overrides as JSON

## Controls
- `Save & reload` — persists overrides and reloads the app (recommended for dataset changes)
- `Apply now` — applies in-memory without reload
- `Reset overrides` — clears stored overrides and reloads
- `Export overrides JSON` / `Import overrides JSON` — saves the overrides as a file, and reads them from a file

The tab of the pane shows an icon, not a text. The address parameter `?reset` also deletes the stored overrides.

## Version line
The pane shows which version of the OntoGSN ontology the store holds, for example "The store holds OntoGSN-Main 1.4.1." The query `read_ontologyVersion.sparql` reads `owl:versionInfo` and `dc:title` of the ontology IRI `https://w3id.org/OntoGSN/ontology`.

## Exports
- Pane lifecycle: `mount`, `unmount`
