# Changelog

This file lists the notable changes of each version.

The Workbench uses semantic versions, from 0.3.0 on. Each version has a git tag `v<version>`. The first line of a version names the OntoGSN version that the example data and the queries fit.

## [Unreleased]

### Added
- Audit pane: the assurance case of an audit as a map of dots, with a glance and a detail panel. The pane comes from the Assurance Case Hub. It has the views "Template" and "Example", and it takes the full size of its slot.
- `data/examples/rsc_assurance_case.json`: the public example case of the Audit pane, with fictional data.
- `tests/audit_check.mjs`: a test of the data and of the layout of the Audit pane.
- `tools/builder/`: the builder of the assurance case, from the Assurance Case Hub, with its test. It writes the case of the Audit pane, and it reads shared code and data from a clone of the Hub.
- `data/examples/rsc/`: the public example. It holds the argument, the pattern, the domain ontologies, the evidence files, the instantiation, the connections, the built case and the query registry.
- `tools/builder/example.py`: the verbs `run` and `export`. They record the example with the runner of the clone of the Hub, and they write a snapshot of the recording as the files of a case.
- `tools/builder/impacts.py`: the recorder of the change impact analysis of the example, one file per scenario.

### Changed
- `data/ontologies/ontogsn.ttl` is OntoGSN-Main 1.5.0. It is a copy of `ontology/ontogsn-main.ttl`, the new path of the source in OntoGSN. The 17 GSN query files were already the same as their sources.
- The README names the repository `fortiss/ontogsn_workbench`.
- The picture of each pane and the pictures of the README show the current shell. The README has a third picture, of the Audit pane. The two older pictures have the names `images/interface_document_model.png` and `images/interface_table_tree.png`.
- The README files of core and of the panes name the current files, queries, events and parameters. `ARCHITECTURE.md` has a convention for the pictures.
- Names follow one form. The table root is `#table-root`, the converter elements are `#converter-*`, and the files are `query_service.js`, `bridge_graph_document.css`, `model.car_config.js` and `panes/chat/image.png`. The panes have no default export.

### Removed
- Terminal pane: the events `terminal:print` and `terminal:run`. No pane sent them.

## [0.3.0] - 2026-12-05

The example data and the queries fit OntoGSN-Main 1.4.1. These entries cover the changes from 2025-12-17 to 2026-12-05.

### Added
- Shell: an application bar, one tab strip for each slot, a divider between the two slots, and a full-size mode for one slot.
- `core/app.config.js`: the name of the instance and one entry for each tab. PaneManager builds the tabs and the pane roots from it.
- Panes: checklist, terminal and settings.
- A bridge between the graph and the document. A double-click on an element opens its passage, and a double-click on a passage marks its element.
- A dark theme.
- Graph pane: the OntoGSN rules as check boxes, and the marks "in doubt" and "defeated". The car challenge now puts G1.2 in doubt and defeats it.
- Graph pane: a challenge to a context, to another challenge or to a relationship. An element with no relation shows in a row below the graph.
- Editor pane: one action for each write query of OntoGSN.
- Converter pane: a button that loads the result into the store.
- Settings pane: the OntoGSN version of the store.
- Graph pane: the button "Reset data" loads the data again from the files, because a rule has no inverse.
- Document pane: the tooltip of a tag shows the identifier and the statement of the element.
- `tests/query_check.py`: a test that compares the row counts of each query with a record.
- `ARCHITECTURE.md` with the approach, the conventions and the rules.
- `vendor/VENDOR.json` with the version, the license and the checksum of each vendor file, and `NOTICE`.
- `.editorconfig` with the code format.
- `launch_server.ps1`: a script that starts a local web server on Windows.

### Changed
- The license is Apache 2.0. It was MIT.
- The example data and the queries use OntoGSN-Main 1.4.1. The ontology and 17 rules and write queries are copies from OntoGSN. The document links use the OntoGSN Augmentation.
- The folders are `core/`, `panes/`, `bridges/`, `data/` and `vendor/`. The code was in `assets/`.
- Core has one module for each task: boot, PaneManager, event bus, query facade, RDF store, and the helpers by role.
- `core/events.js` lists each event with its payload, its emitter and its listeners.
- A pane loads when its tab opens. It takes the query facade from the parameters of `mount`.
- A pane draws again after a change of the store (`store:changed`).
- A query template names a parameter as `{{NAME}}`, and one function escapes each value by its kind.
- The model pane reads the car parts, the roof loads and the overload rule from the store.
- The OpenRouter API key stays in the session storage of the browser tab.
- D3 and Oxigraph are files in `vendor/`, so the Workbench starts without a network. N3 is not a dependency now.
- The welcome text is in plain English and describes the current menus.
- Graph pane: the zoom and the fit go down to the scale 0.1, so the view "All" fits the pane. In a low pane, the legend starts closed.
- The query files of the car challenge use the word "challenge": `delete_`, `read_` and `write_challenge_overloadedCar.sparql`, and `propagate_challenge.sparql`. The legend keeps the GSN word "defeater".

### Fixed
- The tag lookup of the document pane, the chat context query and the module view.
- Five defects in the chat, the query service, the graph rules, the model pane and the store.
- The example data gives no result with the SHACL shapes 1.4.0 of OntoGSN.
- The repository holds no API key.

### Removed
- Unused helpers, exports, events and debug output.
- The audio, video and image panes. They are on the branch `media-panes`, and they come back when they use the store.

## [0.2.0] - 2025-12-16

### Added
- Chat pane with correct wiring.
- Welcome pane.

### Changed
- Updated welcome.md.
- Auto-populated welcome pane with content.
- Placed external scripts into vendor folder.
- Improved link conversion & added doc.
- Placed buttons into table pane.
- Spin-off table pane into table.js.
- Working code display pane w/ examples.

### Fixed
- Issues with competing pane handling via converter and editor.
- Duplicate code.
- Converter errors.
- Small issues and documented in js/readme.
- Pane-button handling bug.

## [0.1.0] - 2025-12-05

This release covers the initial development of the application, from the first commit to a functional version with several key features.

## [0.0.4] - 2025-12-03

### Added
- A `LICENSE` file was added to the project.

### Changed
- The main `README.md` was improved.
- Further small improvements were made to documentation and naming conventions.

## [0.0.3] - 2025-11-29

### Added
- An editor pane (`editor.js`) was added, allowing users to view and edit data.
- A document view (`document.js`) was created, with the ability to show tooltips generated from SPARQL queries.
- Functionality to update the model based on checkbox interactions was added, using SPARQL `UPDATE` queries.
- Documentation was added to the root folder and many subfolders in the form of `README.md` files.

### Changed
- The folder structure was refactored for better organization, moving assets into an `assets` directory with `css`, `js`, `data`, and `images` subdirectories.
- The visualization was modified to better align with the GSN (Goal Structuring Notation) standard.
- The performance of the model visualization was improved.
- Pane naming procedures were refactored for consistency.
- A major refactoring effort was undertaken to improve the codebase.
- The styling was improved, and `test.css` was renamed to `app.css`.

### Fixed
- Issues with the legend and node visualization were resolved.

### Removed
- An unused "reset cache" button was removed from the UI.

## [0.0.2] - 2025-11-23

### Added
- A working 3D car model was integrated into the viewer.
- A JavaScript-based converter (`converter.js`) was created to handle `asce_ontogsn` data, although it was initially untested.

### Changed
- The integration of the 3D model was improved for better performance and user experience.
- The `car_model` branch was merged into `main` via a pull request.

## [0.0.1] - 2025-11-15

### Added
- `index.html` as the main entry point.
- Initial JavaScript files for handling the graph (`graph.js`), model (`model.js`), and UI panes (`panes.js`).
- CSS for styling the application (`app.css`, `graph.css`).
- A chat module (`chat.js`) was added for user interaction.
