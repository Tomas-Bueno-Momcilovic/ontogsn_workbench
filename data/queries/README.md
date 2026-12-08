# SPARQL Queries

This directory contains all the SPARQL queries used by the frontend application to read from and write to the in-browser triplestore.

| Query | Purpose |
| :--- | :--- |
| `delete_challenge_overloadedCar.sparql` | **Deletes** the challenge that `write_challenge_overloadedCar.sparql` inserts, and the `gsn:inDoubt` and `gsn:defeated` values of the goal that it challenges. |
| `list_modules.sparql` | **Selects** all `gsn:Module` instances and their labels, used to populate the module selection bar at the bottom of the UI. |
| `propagate_challenge.sparql` | **Selects** all nodes in the hierarchy that are affected by a specific `gsn:Defeater`, traversing up the `supportedBy` chain from the challenged goal. |
| `propagate_context.sparql` | **Selects** all nodes that are supported by (or are descendants of) a top-level element that is in the context of a specific IRI. Used for highlighting the graph. |
| `propagate_overloadedCar.sparql` | **Selects** all car part IRIs that are affected when the "overloaded car" rule is active. |
| `read_all_collections.sparql` | **Selects** all `prov:Collection` instances, the context they are about, and their members. |
| `read_all_goals.sparql` | **Selects** each goal with its label and its module. The terminal pane runs it. |
| `read_all_nodes.sparql` | **Selects** and formats all GSN nodes with their type, ID, and statement into a single human-readable string for display. |
| `read_all_relations.sparql` | **Selects** all relationships between GSN nodes, showing the source, relationship type, and target(s). |
| `read_all_solutions.sparql` | **Selects** each solution with its label and its module. The terminal pane runs it. |
| `read_carLoadWeight.sparql` | **Selects** and calculates the current total weight of "active" loads on the car roof and retrieves the maximum allowed roof load from the ontology. |
| `read_carParts.sparql` | **Selects** one row for each part of the car, with its shape, its pose and its style. The model pane builds the 3D model from the rows. |
| `read_challenge_overloadedCar.sparql` | **Selects** the challenge of the "overloaded car" rule when it is in the store. The graph pane sets the rule checkbox from the result. |
| `read_chatContext.sparql` | A template query to **select** the elements whose IRI, label, identifier or statement matches a pattern. The chat pane finds the elements for a question with it. |
| `read_chatNeighborhood.sparql` | A template query to **select** the triples of a list of elements. The chat pane sends them as the context of a question. |
| `read_docLinkIndex.sparql` | **Selects** each element that links to a passage of a document, with the path of the document and the key of the passage. The bridge marks these elements in the graph. |
| `read_docToGraph.sparql` | A template query to **select** the GSN element that a document passage links to, by the key or the tag of the passage. The bridge between the document and the graph uses it for a double-click on a passage. |
| `read_document.sparql` | **Selects** the URL of the Markdown document that is associated with the main assurance case for display in the "Document" tab. |
| `read_documentEntity.sparql` | A template query to **select** the entity that a tag of a document names, with its properties. An exact match of the identifier, the end of the IRI or the name comes first. A loose match shows only if no exact match exists. |
| `read_goalParentsForChecklist.sparql` | **Selects** the nearest goal above each goal and each solution. The checklist pane builds its hierarchy from the result. |
| `read_goalsForChecklist.sparql` | **Selects** each goal and each solution with its identifier, its statement, its flags, its `wb:done` value, its modules and its supports. The checklist pane lists them. |
| `read_graph.sparql` | **Selects** each `supportedBy`, `inContextOf` and `challenges` relation as text, with the type and the identifier of its two elements. The table pane shows it. |
| `read_graphToDoc.sparql` | A template query to **select** the passage that an element links to. The bridge between the graph and the document uses it for a double-click on a node. |
| `read_ontologyVersion.sparql` | **Selects** the title and the version of the OntoGSN ontology in the store. The settings pane shows them. |
| `read_orchestratorClassifications.sparql` | **Selects** each risk classification of a test case, with its label and its probability. The orchestrator pane runs it on its named graph. |
| `read_orchestratorCoverage.sparql` | **Selects** the average probability of each risk. The orchestrator pane shows it as a bar. |
| `read_orchestratorSelection.sparql` | **Selects** the test cases that the orchestrator selected for each risk, with their order. |
| `read_orchestratorSolutions.sparql` | **Selects** each solution that names a test case with `wb:hasTestCase`. The solution is in the default graph, and the test case is in the named graph of the orchestrator pane. |
| `read_orchestratorTestResults.sparql` | **Selects** each attack of each attack tree, with its prompt, its response and the score of the judge. |
| `read_solutionWithCode.sparql` | A template query to **select** the code file that a solution refers to, with its language and the name of the function. The code pane shows the file. |
| `read_welcomeDoc.sparql` | **Selects** the path of the welcome text for the "Welcome" tab. |
| `rule_checkLoadWeight.sparql` | **Selects** a boolean indicating if the current roof load is compliant with the maximum weight, and calculates the amount of overweight if applicable. |
| `update_box_off.sparql` | **Deletes** the `ex:isActiveLoad` property from the roof box part, marking it as inactive for weight calculations. |
| `update_box_on.sparql` | **Inserts** the `ex:isActiveLoad` property for the roof box part, marking it as active for weight calculations. |
| `update_doneForChecklist.sparql` | A template update that **replaces** the `wb:done` value of one element. The checklist pane runs it when the user changes a check box. |
| `update_luggage_off.sparql` | **Deletes** the `ex:isActiveLoad` property from the luggage part, marking it as inactive. |
| `update_luggage_on.sparql` | **Inserts** the `ex:isActiveLoad` property for the luggage part, marking it as active. |
| `visualize_defeated_nodes.sparql` | **Selects** all nodes that are marked as `gsn:defeated true` for highlighting. |
| `visualize_doubt_nodes.sparql` | **Selects** all nodes that are marked as `gsn:inDoubt true` for highlighting. |
| `visualize_graph.sparql` | **Selects** all core GSN triples (supportedBy, inContextOf, challenges) to render the entire assurance case graph, and each element with no relation, as a row with no `?p`. For a challenge to a `gsn:Relationship`, it also gives the two ends of the relationship (`?relS`, `?relO`). |
| `visualize_graph_by_module.sparql` | A template query to **select** all visualizable triples (`?s ?p ?o`) that belong to a specific `gsn:Module`, and each element of the module with no relation, as a row with no `?p`. For a challenge to a `gsn:Relationship`, it also gives the two ends of the relationship (`?relS`, `?relO`). |
| `visualize_invalid_nodes.sparql` | **Selects** all nodes that are explicitly marked as `gsn:valid false` for highlighting. |
| `visualize_layers.sparql` | **Selects** nodes and their corresponding "defence-in-depth" layers for rendering the layered or swimlane visualization. |
| `visualize_undev_nodes.sparql` | **Selects** all nodes that are considered undeveloped, either by being explicitly marked or by being a Goal/Strategy with no further support. A node with `gsn:undeveloped false` is not in the result. |
| `visualize_untrue_nodes.sparql` | **Selects** all nodes that are explicitly marked as `gsn:true false` for highlighting. |
| `visualize_valid_nodes.sparql` | **Selects** all nodes that are explicitly marked as `gsn:valid true` for highlighting. |
| `write_challenge_overloadedCar.sparql` | **Inserts** a goal that challenges the goal G1.2 (`gsn:challenges`), if the active load on the roof is above the limit. The new goal is true (`gsn:true true`), so the rule `RL-GSN-challenge_doubt.rq` puts G1.2 in doubt. The new goal is developed (`gsn:undeveloped false`), so the rule `RL-GSN-undeveloped_defeat.rq` then defeats G1.2. The query does not assert `gsn:Defeater`, because OntoGSN infers that class for a goal that challenges. |

## Templates

A template query names a parameter as `{{NAME}}`, with no angle brackets and no quotes around it. The pane fills the template with `fillTemplate` from `core/rdf/sparql.js`, and gives each value with its kind: `asIri`, `asIris` or `asLiteral`. The kind decides the escape. `tests/query_counts.json` holds one example value for each parameter.

## Queries of OntoGSN

A file with the extension `.rq` is a copy of a query of OntoGSN, from `ontology/queries/` in the OntoGSN repository. The file keeps its OntoGSN name, which is the ID of the query. Do not edit such a file here. Change it in OntoGSN, and copy it again.

A write query (`WQ`) holds its parameters in its first `VALUES` block, with one row of example values. It finds an element by its `schema:identifier`. The editor pane makes one field for each variable of the block.

| Query | Purpose |
| :--- | :--- |
| `RL-GSN-assumption_invalidation.rq` | Rule. **Sets** `gsn:valid false` on each element that is in the context of an invalid `gsn:Assumption`. |
| `RL-GSN-challenge_defeat.rq` | Rule. **Sets** `gsn:defeated true` on each element that a valid `gsn:Solution` challenges. |
| `RL-GSN-challenge_doubt.rq` | Rule. **Sets** `gsn:inDoubt true` on each element that a true goal challenges. |
| `RL-GSN-contradictory_goal_truth.rq` | Rule. **Sets** `gsn:valid false` on each true element that has a false goal as its support. |
| `RL-GSN-solution_propagation_false.rq` | Rule. **Sets** `gsn:true false` on each element that has a false `gsn:Solution` as its support. |
| `RL-GSN-undeveloped_defeat.rq` | Rule. **Sets** `gsn:defeated true` on each element in doubt that a developed goal (`gsn:undeveloped false`) challenges. |
| `WQ-GSN-create_goal_under_parent.rq` | **Inserts** a goal below an element. |
| `WQ-GSN-create_strategy_between_goals.rq` | **Inserts** a strategy between an element and the elements that support it. |
| `WQ-GSN-create_solution_with_artefact.rq` | **Inserts** a solution below a goal, and the artefact that the solution refers to. |
| `WQ-GSN-create_context_for_goal.rq` | **Inserts** a context for an element. The context refers to an artefact that is in the store. |
| `WQ-GSN-create_challenge_to_element.rq` | **Inserts** an element that challenges another element. |
| `WQ-GSN-update_element_statement.rq` | **Replaces** the statement of an element. |
| `WQ-GSN-update_mark_element_invalid.rq` | **Sets** `gsn:valid false` on an element. |
| `WQ-GSN-update_solution_artefact.rq` | **Replaces** the artefact that a solution refers to. |
| `WQ-GSN-delete_support_link.rq` | **Deletes** one link between two elements. The two elements stay. |
| `WQ-GSN-delete_challenge_and_its_effects.rq` | **Deletes** a challenge, and the doubt and defeat flags of its target. |
| `WQ-GSN-delete_element_and_its_links.rq` | **Deletes** an element and each link to it or from it. |
