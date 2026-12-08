# Unused tabs of the Assurance Case Hub

The Audit pane comes from the page "Assurance case" of the Assurance Case Hub. The Hub had two more pages and one card. This folder stores them. The Workbench does not load a file of this folder.

The files have the names, the content and the code format of their source. They are not adapted to the Workbench: they use the colors of the Hub, they have no dark theme, and their paths point to the pages of the Hub.

| File | Content | What it needs before it can run |
| :--- | :--- | :--- |
| `links_tab/links.html`, `links_tab/links.js` | The page "Links". It draws the branch of one control claim, and below it the items of the knowledge graph that the branch is bound to. | The file `links.json`, which the builder of the case writes for each claim. For the example it is `data/examples/rsc/assurance/built/links.json`. |
| `audit_tab/audit.html`, `audit_tab/audit.js` | The page "Audit". It draws the compliance process as a diagram with one lane for each role. The part "Overview" shows the queries of each step. The part "Run" drives one run of the process. | A server with the paths `/api/process` and `/api/run`. The runner of the process is not in the Workbench. The diagram itself needs no server. |
| `audit_tab/audit-card.js` | The card "Audit" of the page "Assurance case". It runs each automated mechanism and takes the review of each manual mechanism. | A server with the paths `/api/audit` and `/api/audit/review`. |
| `api.js` | The client that the pages use for each request to the server of the Hub. | The server of the Hub. |
| `styles.css` | The style sheet of the Hub, for the three pages. `../audit.css` holds the part for the map with the colors of the Workbench. | Nothing. |

`TODO.md` in the repository root has one task for the page "Links" and one task for the page "Audit".
