# Panes

A pane is one view of the Workbench. Each pane has its own folder, and the `README.md` of the folder gives the details.

`PANES` in `core/app.config.js` has one entry for each tab, and PaneManager builds the tab strip from it. The table has the same rows in the same order. To add a pane, add its folder and one entry in `PANES`, and then add a row here. `ARCHITECTURE.md` in the repository root gives the rules for a pane.

| Tab | Slot | Folder | Task of the pane |
| :--- | :--- | :--- | :--- |
| Welcome | left | `document/` | Shows the welcome text. The tab opens the document pane with the query `read_welcomeDoc.sparql`. |
| Table | left | `table/` | Shows the result of a read query as a table. |
| Checklist | left | `checklist/` | Lists the goals and the solutions with a check box, and writes the value `wb:done` to the store. |
| Editor | left | `editor/` | Gives a form for each write query of OntoGSN, and runs the query on the store. |
| Document | left | `document/` | Shows a Markdown document. A tag in the text shows its entity from the store. A marked passage links to an element of the graph. |
| Code | left | `code/` | Shows the code file that a solution refers to. |
| Terminal | left | `terminal/` | Gives a command line for read queries and for actions of the page. |
| Converter | left | `converter/` | Converts an ASCE file (`.axml`) to Turtle. The user can save the result or load it into the store. |
| Chat | left | `chat/` | Sends a question to a model of OpenRouter, with the elements of the store that fit the question. |
| Settings | left | `settings/` | Shows and changes the base IRIs, the paths and the datasets of the store. It also shows the OntoGSN version of the store. |
| Tree | right | `graph/` | Draws the argument as a GSN graph, with the marks and the rules of its toolbar. |
| Layer | right | `layers/` | Draws the argument in lanes, one lane for each layer of the defence-in-depth model. |
| Model | right | `model/` | Draws the car of the example data in 3D. The switches for the roof load write to the store. |
| Audit | right | `audit/` | Draws the assurance case of an audit as a map of dots, with a glance and a detail panel. The pane takes the full size of its slot. It reads a data file, not the store. |
| Orchestrator | right | `orchestrator/` | Shows the test cases, the attacks and the risk classifications of an adversarial test run. It loads its own ontologies into a named graph. The repository does not hold these ontologies. |

The tabs "Welcome" and "Document" open the same pane. The Playground of the OntoGSN website has no terminal pane.

The audio, video and image panes are on the branch `media-panes`. They come back when they use the store.

## Files of a pane

| File | Content |
| :--- | :--- |
| `<name>.js` | The pane module. It exports `mount`, and it can export `resume`, `suspend` and `unmount`. A large pane has more modules, for example `graph.app.js` and `graph.view.js`. |
| `<name>.html` | The template of the pane. The wiring is in `data-*` attributes. |
| `<name>.css` | The style sheet of the pane. Colors come from the CSS variables of `core/app.css`. |
| `README.md` | The description of the pane, with a picture. |
| `image.png` | The picture of the pane: its slot at full size, with the example data. `ARCHITECTURE.md` gives the sizes. |
