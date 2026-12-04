# OntoGSN Workbench 
*Ontology-based framework for semantic management and extension of assurance cases*

![Screenshot showing two interface views: a Markdown document view on the left detailing an assurance case, and a 3D interactive car model view on the right highlighting vehicle parts and displaying roof load status.](images/interface_docVSmodel.PNG "Interface, document view (left pane) and model view (right pane).")

![Screenshot showing two interface views: a scrollable table displaying GSN node details (ID, type, statement) on the left, and a graph visualization of an OntoGSN assurance case with interconnected nodes and edges on the right.](images/interface_tableVSgraph.PNG "Interface, table view (left pane) and graph view (right pane).")

This is the client-side OntoGSN workbench for visualizing, interacting and building on Goal Structuring Notation (GSN v3) assurance cases. The interface has two facets:
1. a **prototypical app** for users to explore complex arguments, view underlying data in different ways, and dynamically integrate domain ontologies;
2. an **open sandbox** for developers to test and extend what is possible with assurance cases and related artifacts (e.g., models, documents, code, etc.).

The interface leverages an in-browser RDF triple store via Oxigraph to load and query ontologies, visualizing them as interactive 2D graphs (using D3.js) and 3D models (using Three.js).

## Table of Contents
```
- Structure
- How to Use This
```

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
├───images
└───tests            the query test
```

[ARCHITECTURE.md](ARCHITECTURE.md) describes the layers, the life cycle of a pane, the conventions, the rules and the tests. Read it before you change the code. The folders [core](core/README.md), [panes](panes/README.md) and [data](data/README.md) have their own README files.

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
git clone https://github.com/Tomas-Bueno-Momcilovic/html_ontogsn_test.git path/ontogsn_sandbox
```

2. Navigate to the folder with the cloned repo.

```bash
cd path/ontogsn_sandbox
```

3. Start your HTTP server on your chosen port (default: `8000`).

```bash
python -m http.server 8000
```

4. Open your web browser and navigate to `http://localhost:8000` (or the port you specified).

### Customize the data

To use the web app with your data [³](#footnote-id), follow the steps below:
1. Create your GSN assurance case as an ontology.
2. Create (or reuse) your domain ontologies, and add hooks to your assurance case.
3. Save the ontologies as `.ttl` (Turtle) files and place them in `data/ontologies/`.
4. Open `core/rdf/config.js` and add your ontology prefixes and paths following the syntax below. A path that starts with `@data/` is relative to the `data/` folder.
```js
// PREFIXES
// --OntoGSN prefix (KEEP THIS)
export const BASE_ONTO = "https://w3id.org/OntoGSN/ontology#";
// --Assurance case prefix (REPLACE THIS)
export const BASE_CASE = "https://w3id.org/OntoGSN/cases/ACT-FAST-robust-llm#";
// --Domain ontology prefix (REPLACE THIS)
export const BASE_CAR  = "https://example.org/car-demo#";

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
This interface is relatively easy to extend and run in a sandbox environment. A new view is a pane. To add a pane, follow the steps below.
1. Create a folder in `panes/` with a single-view and self-contained JavaScript file (or set of files). The folder `panes/editor/` is a small example.

| Property       | Our suggestion |
| -------------- | -------------- |
| single-view    | Keep each view limited to one "page" that is easy to put and read in one vertical half of a standard laptop screen with HD resolution (1280×720). |
| self-contained | A pane does not import another pane. It takes the query facade and the event bus from the parameters of `mount`. Put each library that the pane needs in `vendor/`, or load it from an online source. |

2. Add one entry to `PANES` in `core/app.config.js`. The entry names the slot (left or right), the label of the tab and the module. Core builds the tab and loads the module when the user opens the tab.
3. Read the conventions in [ARCHITECTURE.md](ARCHITECTURE.md). If you believe that your pane would be a good contribution to the interface hosted by us, get in touch.


### Footnotes

<a name="footnote-id"></a>
¹ *Make sure you install Python version 3.12 or higher for your chosen operating system (e.g., Windows) from [python.org](https://www.python.org/downloads/).*

² *If you're new to `git`, I recommend downloading and installing Github Desktop from *[github.com](https://docs.github.com/en/desktop/installing-and-authenticating-to-github-desktop/installing-github-desktop)*, and following the steps in their [documentation](https://docs.github.com/en/desktop/adding-and-cloning-repositories/cloning-a-repository-from-github-to-github-desktop).*

³ *You can also replace or extend the content of the example `.ttl` files without changing anything in `core/rdf/config.js`. However, we recommend adapting the names of files and variables for readability purposes.*

⁴ *You are free to use an LLM to help with the extension. We have had a positive experience with ChatGPT 5/5.1 in "Extended Thinking" mode (as of November 2025).*
