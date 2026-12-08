# OntoGSN Workbench 
*Ontology-based framework for semantic management and extension of assurance cases*

![Screenshot of the Workbench with two panes. The left pane shows a Markdown report about the demo car, with a tooltip that gives the identifier and the type of the roof rack. The right pane shows the 3D model of the car with a box on its roof, and a roof load of 45 kg out of 50 kg.](images/interface_document_model.png "Document tab (left pane) and Model tab (right pane).")

![Screenshot of the Workbench with two panes. The left pane shows a table with the kind, the identifier and the statement of each element. The right pane shows the GSN graph of the car case, with three rules switched on and the goal G1.2 marked as in doubt and defeated.](images/interface_table_tree.png "Table tab (left pane) and Tree tab (right pane).")

![Screenshot of the Workbench with the Audit tab at full size. A map of dots shows the assurance case of an audit, with the top goal open as a text box. A side column shows the name of the case, the number of satisfied goals and the details of the top goal.](images/interface_audit.png "Audit tab at full size.")

This is the client-side OntoGSN workbench for visualizing, interacting and building on Goal Structuring Notation (GSN v3) assurance cases. The interface has two facets:
1. a **prototypical app** for users to explore complex arguments, view underlying data in different ways, and dynamically integrate domain ontologies;
2. an **open sandbox** for developers to test and extend what is possible with assurance cases and related artifacts (e.g., models, documents, code, etc.).

The interface leverages an in-browser RDF triple store via Oxigraph to load and query ontologies, visualizing them as interactive 2D graphs (using D3.js) and 3D models (using Three.js).

## Table of Contents

- [Structure](#structure)
- [How to Use This](#how-to-use-this)
  - [Deploy locally](#deploy-locally)
  - [Customize the data](#customize-the-data)
  - [Extend and test](#extend-and-test-work-in-progress)

## Structure

```
.
├───index.html       the page and the import map
├───core             the shell, the store, the query facade and the configuration
├───panes            one folder per pane
├───bridges          links between two panes
├───data
│   ├───ontologies   the Turtle files that the store loads
│   ├───queries      one SPARQL file per query
│   ├───documents    the Markdown documents and their pictures
│   └───examples     example input files
├───vendor           the library files
├───images           the icon of the page and the pictures of this file
├───tests            the query test and the test of the Audit pane
└───tools            the builder of the assurance case of the Audit pane
```

[ARCHITECTURE.md](ARCHITECTURE.md) describes the layers, the life cycle of a pane, the conventions, the rules and the tests. Read it before you change the code. The folders [core](core/README.md), [panes](panes/README.md) and [data](data/README.md) have their own README files, and each pane has a README file with a picture. [CHANGELOG.md](CHANGELOG.md) lists the changes of each version.

## How to Use This

If you just want to see how the interface works, check out our [OntoGSN Playground](https://fortiss.github.io/OntoGSN/playground/) from your browser, preferably on the PC. Mobile devices are currently not supported.

For more advanced use cases, follow the instructions below.

#### >> Note for less technical users

The current version of the interface is **not yet** easy to deploy or extend for users who are not comfortable with coding. 

However, we may change this in the future, and will be happy to support less technical users (e.g., *assurance engineers*) who would nonetheless like to contribute in the meantime. If you fit that description, please reach out to me via `momcilovic [at] fortiss [dot] org`.


### Deploy locally

To deploy this application locally, you need to clone this repository and serve the `index.html` file using a local web server. 

Steps using Python[¹](#footnote-id) from your terminal:

1. Clone this repository with `git`[²](#footnote-id).
```bash
git clone https://github.com/fortiss/ontogsn_workbench.git path/ontogsn_workbench
```

2. Navigate to the folder with the cloned repo.

```bash
cd path/ontogsn_workbench
```

3. Start your HTTP server on your chosen port (default: `8000`).

```bash
python -m http.server 8000
```

4. Open your web browser and navigate to `http://localhost:8000` (or the port you specified).

On Windows without Python, the script `launch_server.ps1` does step 3. Run `.\launch_server.ps1 -Port 8000` in PowerShell from the folder of the repo.

The Workbench keeps the settings and the layout in the storage of the browser. To start again from the defaults, open `http://localhost:8000/?reset`.

### Customize the data

To use the web app with your data [³](#footnote-id), follow the steps below:
1. Create your GSN assurance case as an ontology.
2. Create (or reuse) your domain ontologies, and add hooks to your assurance case.
3. Save the ontologies as `.ttl` (Turtle) files and place them in `data/ontologies/`.
4. Open `core/rdf/config.js` and add your ontology prefixes and paths following the syntax below. A path that starts with `@data/` is relative to the `data/` folder.
```js
// PREFIXES
// --OntoGSN prefix (KEEP THIS)
const BASE_ONTO = "https://w3id.org/OntoGSN/ontology#";
// --Assurance case prefix (REPLACE THIS)
const BASE_CASE = "https://w3id.org/OntoGSN/cases/ACT-FAST-robust-llm#";
// --Domain ontology prefix (REPLACE THIS)
const BASE_CAR  = "https://example.org/car-demo#";

export const BASES = {
  onto: BASE_ONTO,
  case: BASE_CASE,
  car : BASE_CAR,
  // ...
};

// FILE PATHS
export const PATHS = {
  // --OntoGSN path (KEEP THIS)
  onto    : "@data/ontologies/ontogsn.ttl",
  // --Assurance case path (REPLACE THIS)
  example : "@data/ontologies/example_ac.ttl",
  // --Domain ontology path (REPLACE THIS)
  car     : "@data/ontologies/car.ttl",
  // ...
```
5. In the same file, add each new path and its prefix to the list in `_buildDefaultDatasets()`. The store loads the files in the order of this list.
```js
function _buildDefaultDatasets() {
  return [
    // OntoGSN (KEEP THIS)
    { path: PATHS.onto,    base: BASES.onto },
    // Assurance case (REPLACE IF NOT example)
    { path: PATHS.example, base: BASES.case },
    // Domain ontology (REPLACE IF NOT car)
    { path: PATHS.car,     base: BASES.car  },
    // ...
  ];
}
```
6. Run `python tests/query_check.py`. The test runs each query against your data and shows each count that differs from the record. [ARCHITECTURE.md](ARCHITECTURE.md#tests) describes the test.

### Extend and test (WORK IN PROGRESS)
This interface is relatively easy to extend and run in a sandbox environment [⁴](#footnote-id). A new view is a pane. To add a pane, follow the steps below.
1. Create a folder in `panes/` with a single-view and self-contained JavaScript file (or set of files). The folder `panes/editor/` is a small example.

| Property       | Our suggestion |
| -------------- | -------------- |
| single-view    | Keep each view limited to one "page" that is easy to put and read in one vertical half of a standard laptop screen with HD resolution (1280×720). |
| self-contained | A pane does not import another pane. It takes the query facade and the event bus from the parameters of `mount`. Put each library that the pane needs in `vendor/`, or load it from an online source. |

2. Add one entry to `PANES` in `core/app.config.js`. The entry names the slot (left or right), the label of the tab and the module. Core builds the tab and loads the module when the user opens the tab.
3. Add a `README.md` with a picture (`image.png`) to the folder, and one row to the table in [panes/README.md](panes/README.md).
4. Run the two tests: `python tests/query_check.py` and `node tests/audit_check.mjs`.
5. Read the conventions in [ARCHITECTURE.md](ARCHITECTURE.md). If you believe that your pane would be a good contribution to the interface hosted by us, get in touch.


### Footnotes

<a name="footnote-id"></a>
¹ *Make sure you install Python version 3.12 or higher for your chosen operating system (e.g., Windows) from [python.org](https://www.python.org/downloads/).*

² *If you're new to `git`, I recommend downloading and installing Github Desktop from *[github.com](https://docs.github.com/en/desktop/installing-and-authenticating-to-github-desktop/installing-github-desktop)*, and following the steps in their [documentation](https://docs.github.com/en/desktop/adding-and-cloning-repositories/cloning-a-repository-from-github-to-github-desktop).*

³ *You can also replace or extend the content of the example `.ttl` files without changing anything in `core/rdf/config.js`. However, we recommend adapting the names of files and variables for readability purposes.*

⁴ *You are free to use an LLM to help with the extension. We have had a positive experience with ChatGPT 5/5.1 in "Extended Thinking" mode (as of November 2025).*
