# SPARQL Queries

This directory contains all the SPARQL queries used by the frontend application to read from and write to the in-browser triplestore.

| Query | Purpose |
| :--- | :--- |
| `delete_defeater_overloadedCar.sparql` | **Deletes** the challenge that `write_defeater_overloadedCar.sparql` inserts, and the `gsn:inDoubt` and `gsn:defeated` values of the goal that it challenges. |
| `list_modules.sparql` | **Selects** all `gsn:Module` instances and their labels, used to populate the module selection bar at the bottom of the UI. |
| `propagate_context.sparql` | **Selects** all nodes that are supported by (or are descendants of) a top-level element that is in the context of a specific IRI. Used for highlighting the graph. |
| `propagate_defeater.sparql` | **Selects** all nodes in the hierarchy that are affected by a specific `gsn:Defeater`, traversing up the `supportedBy` chain from the challenged goal. |
| `propagate_overloadedCar.sparql` | **Selects** all car part IRIs that are affected when the "overloaded car" rule is active. |
| `read_all_collections.sparql` | **Selects** all `prov:Collection` instances, the context they are about, and their members. |
| `read_all_nodes.sparql` | **Selects** and formats all GSN nodes with their type, ID, and statement into a single human-readable string for display. |
| `read_all_relations.sparql` | **Selects** all relationships between GSN nodes, showing the source, relationship type, and target(s). |
| `read_carLoadWeight.sparql` | **Selects** and calculates the current total weight of "active" loads on the car roof and retrieves the maximum allowed roof load from the ontology. |
| `read_defeater_overloadedCar.sparql` | **Selects** the challenge of the "overloaded car" rule when it is in the store. The graph pane sets the rule checkbox from the result. |
| `read_docToGraph.sparql` | A template query to **select** the GSN element that a document passage links to, by the key or the tag of the passage. The bridge between the document and the graph uses it for a double-click on a passage. |
| `read_document.sparql` | **Selects** the URL of the Markdown document that is associated with the main assurance case for display in the "Document" tab. |
| `rule_checkLoadWeight.sparql` | **Selects** a boolean indicating if the current roof load is compliant with the maximum weight, and calculates the amount of overweight if applicable. |
| `update_box_off.sparql` | **Deletes** the `ex:isActiveLoad` property from the roof box part, marking it as inactive for weight calculations. |
| `update_box_on.sparql` | **Inserts** the `ex:isActiveLoad` property for the roof box part, marking it as active for weight calculations. |
| `update_luggage_off.sparql` | **Deletes** the `ex:isActiveLoad` property from the luggage part, marking it as inactive. |
| `update_luggage_on.sparql` | **Inserts** the `ex:isActiveLoad` property for the luggage part, marking it as active. |
| `visualize_defeated_nodes.sparql` | **Selects** all nodes that are marked as `gsn:defeated true` for highlighting. |
| `visualize_doubt_nodes.sparql` | **Selects** all nodes that are marked as `gsn:inDoubt true` for highlighting. |
| `visualize_graph_by_module.sparql` | A template query to **select** all visualizable triples (`?s ?p ?o`) that belong to a specific `gsn:Module`. |
| `visualize_graph.sparql` | **Selects** all core GSN triples (supportedBy, inContextOf, challenges) to render the entire assurance case graph. |
| `visualize_invalid_nodes.sparql` | **Selects** all nodes that are explicitly marked as `gsn:valid false` for highlighting. |
| `visualize_layers.sparql` | **Selects** nodes and their corresponding "defence-in-depth" layers for rendering the layered or swimlane visualization. |
| `visualize_untrue_nodes.sparql` | **Selects** all nodes that are explicitly marked as `gsn:true false` for highlighting. |
| `visualize_undev_nodes.sparql` | **Selects** all nodes that are considered undeveloped, either by being explicitly marked or by being a Goal/Strategy with no further support. |
| `visualize_valid_nodes.sparql` | **Selects** all nodes that are explicitly marked as `gsn:valid true` for highlighting. |
| `write_defeater_overloadedCar.sparql` | **Inserts** a goal that challenges the goal G1.2 (`gsn:challenges`), if the active load on the roof is above the limit. The new goal is true (`gsn:true true`), so the rule `RL-GSN-challenge_doubt.rq` puts G1.2 in doubt. The query does not assert `gsn:Defeater`, because OntoGSN infers that class for a goal that challenges. |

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
