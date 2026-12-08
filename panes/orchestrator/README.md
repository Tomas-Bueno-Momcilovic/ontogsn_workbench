# Orchestrator Pane

Shows the evidence of an adversarial test run of a language model: the test cases, the attacks on each case, and the risk classification of each response. The data are the results of a test orchestrator, as ontologies.

![Screenshot of the Orchestrator pane: a bar with the numbers of cases, tests and classifications, a risk list and a filter field, the panels "Selection" and "Coverage", and one card for each test case with a table of its risks.](image.png)

## Data

The pane reads five Turtle files from `panes/orchestrator/ontos/`. The repository does not hold them, and `.gitignore` names the folder. With no files, the pane shows empty panels and the number of files that are not there.

| File | Content |
| :--- | :--- |
| `tap.ttl` | The attack trees of the method "Tree of Attacks with Pruning", with the prompt and the response of each attack. |
| `tapGuardianSelection.ttl` | The test cases that the orchestrator selected for each risk. |
| `testCaseGuardianClassification.ttl` | The label and the probability of each risk, for each test case. |
| `harmbench_targets_text.ttl` | The test cases of HarmBench. |
| `graniteGuardian.ttl` | The risks of the Granite Guardian model. |

The pane loads the files into the named graph `https://w3id.org/OntoGSN/workbench#orchestrator`, one time for each page load and again after "Reset data". A query of another pane reads the default graph, so it does not see these triples. In the default graph, they made the Tree tab slow.

## How it works
- The template `orchestrator.html` names the graph, the Turtle files and the five queries in `data-*` attributes
- Each query names the graph with `FROM`. `read_orchestratorSolutions.sparql` joins a solution of the default graph with a test case of the named graph
- The pane builds one record for each test case from the rows, and shows the first 50 records as cards
- A card shows the risk with the label "Yes" as its headline, the table of the risks, and the prompt, the output and the verdict of the final attack

## Controls
- **Risk list**: shows the cases of one risk
- **Filter**: text search across the case name, the risks, the prompts and the outputs
- **Refresh**: runs the queries again
- **Export**: saves the cases of the list as a JSON file
- **Selection**: a click on a case sets the filter to the case
- **Focus**: marks the solution of the case in the Tree tab. The button is off for a case with no solution
- **Copy prompt**, **Copy output**: copy the text of the final attack

## Events
- Emits `graph:highlight` with `{ iris, replace, show }` for the button "Focus"
- Listens: `store:changed`. After a reset of the data, the pane loads its files again on its next refresh

## Link to the assurance case

`read_orchestratorSolutions.sparql` finds a solution that names a test case with `wb:hasTestCase`. The example data have no such triple yet, so each card shows "no solution".

## Data dependencies
Files expected under `data/queries/`:
- `read_orchestratorSelection.sparql`
- `read_orchestratorTestResults.sparql`
- `read_orchestratorClassifications.sparql`
- `read_orchestratorCoverage.sparql`
- `read_orchestratorSolutions.sparql`

## Pane lifecycle
Exports the standard PaneManager hooks:
- `mount({ root, bus, queries })`
- `resume()` (refresh on focus)
- `suspend()`
- `unmount()`
