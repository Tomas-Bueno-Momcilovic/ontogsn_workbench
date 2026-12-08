# Audit Pane

The pane shows one assurance case of an audit as a map. Each element is a dot, and the color of the dot gives its kind and its status. The case is a public example with fictional data: the Regulatory Software Controls audit of the company "N Financials".

The pane comes from the Assurance Case Hub, a separate tool that builds an assurance case from audit data. The Workbench shows the case that the Hub built. It does not build a case and it does not run a check.

![Screenshot of the Audit pane at full size: three toolbar rows, the legend, the map of dots with the top goal open as a text box, and the side column with the glance and the detail panel.](image.png)

## Features
- Two views of the model. "Example" draws the case. "Template" draws the audit pattern that the case is an instance of
- Two parts of each view. "Map" draws the whole argument, with each defeater as a badge on its target. "Defeaters" draws only the challenged elements, each with its defeaters and their answers
- A double-click on a dot opens the element as a text box. A second double-click closes the box
- The badge next to a branch closes and opens the branch. "Minimize all" and "Expand all" do this for each branch
- A search field with free text and with fields: `id`, `kind`, `status`, `module`, `argument`, `uninstantiated`, `away`, `artefact`. For example, `kind:goal status:sat`
- Filters for the status, the software, the control and the evidence type
- Check boxes that hide the context, the defeaters, the artefacts, the mechanisms, the data references and the snippets
- A zoom, and a button that turns the map from "left to right" to "top to bottom"
- The glance: the name of the case and the number of goals with each status
- The detail panel: the statement of the selected element, its properties, its relations and its evidence
- Keys on the map: the arrow keys move between elements, Shift with the left or right arrow closes or opens a branch, and B opens the element as a box

## Full size
The map needs the width of the page. The pane takes the full size of its slot each time that its tab opens (`maximize` in `core/layout.js`). When the user opens another tab of the slot, the two slots show again.

The user can show the two slots while the pane is open, with the button of the slot or with the Escape key. The pane then puts the glance and the detail panel below the map.

The left slot can take the full size while the pane is open. When the user then shows the two slots again, the pane stays in its half.

## Data
The pane reads one file: `data/examples/rsc_assurance_case.json`. The file has four keys.

| Key | Content |
| :--- | :--- |
| `meta` | The name of the case, the build time and the number of goals with each status. |
| `root` | The identifier of the top goal. |
| `nodes` | One entry for each element, with its kind, its statement, its status and its relations. |
| `pattern` | The audit pattern, with its own `meta`, `root` and `nodes`. |

The builder writes this file (`tools/builder/README.md`). The pane does not read the RDF store, so a change of the store does not change the map.

## Files

| File | Content |
| :--- | :--- |
| `audit.js` | The pane module. It loads the template and the data, and it sets the full size. |
| `audit.app.js` | The view. The first half has no DOM: the layout, the search and the HTML of the panels. The second half draws the map and wires the controls. It keeps the code format of its source in the Hub. |
| `audit.html` | The template: the three toolbar rows, the legend, the map and the side column. |
| `audit.css` | The styles. The colors of the notation have a light and a dark value. |
| `unused/` | The pages of the Hub that the Workbench does not use. See its `README.md`. |

## Services
`createAuditView({ root, data, services })` in `audit.app.js` shows a control only when the pane gives the service for it.

| Service | Control | State |
| :--- | :--- | :--- |
| `reload()` | The refresh button of the Map row. It reads the data file again. | On when `APP.dev` is true. |
| `runMechanism(id)` | "Run now" on an automated mechanism. | Off. It needs a server that runs the check. |
| `recheck()` | "Re-run the checks" in the glance. | Off. It needs a server that runs each check and builds the case again. |

## Storage
The browser stores the state of the view as `ontogsn.audit.view`: the view, the part, the zoom, the direction of the map, the check box "snippets" and the folds of the side column.

## Events
The pane emits no event and listens to no event.

## Test
`node tests/audit_check.mjs` checks the data file and the layout. `ARCHITECTURE.md` describes the test.

## Pane lifecycle
Exports PaneManager hooks:
- `mount({ root, slot })`
- `resume({ slot })`
- `suspend({ slot })`
- `unmount()`
