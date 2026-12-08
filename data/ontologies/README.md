# Ontologies

This directory contains the ontology files (`.ttl`) that define the data models and instances for the OntoGSN application. These files provide the semantic backbone for the assurance cases, domain models, and evidence used throughout the demonstration.

| Ontology | Contents | Purpose |
| :--- | :--- | :--- |
| `ontogsn.ttl` | Core GSN classes (Goal, Strategy, Solution), properties (supportedBy, inContextOf), and SWRL rules. | Provides the formal semantic structure for representing Goal Structuring Notation (GSN) assurance cases as an OWL ontology, enabling automated reasoning. |
| `example_ac.ttl` | Individuals for two assurance cases: one for LLM adversarial robustness (`ACT-FAST`) and one for the car's static load safety. | Serves as the primary instance data for the application demo, combining multiple assurance cases and linking them to other ontologies. |
| `car.ttl` | A `schema:Car` individual with detailed properties (VIN, dimensions, weight), a list of car parts, and custom properties for geometry and spatial relationships. | Provides a detailed, machine-readable model of the demo car and its components, which is used to drive the 3D visualization and as evidence in the assurance case. |
| `car_assurance.ttl` | GSN `Goal`, `Strategy`, `Context`, `Assumption`, and `Solution` individuals that form a specific assurance case about the car's static load safety. | Instantiates the OntoGSN model with a concrete assurance argument for the car demo, linking claims about safety back to the data in `car.ttl`. |
| `defence_in_depth.ttl` | OWL classes for `Layer` and `NISTFunction`, and individuals representing specific cybersecurity layers and NIST Cybersecurity Framework functions. | Models a Defence in Depth security architecture and allows its layers to be formally linked to elements within an assurance case. |
| `harmbench_targets_text.ttl`| A large set of `harmbench:TargetResponse` individuals, each describing a specific harmful LLM output from the HarmBench benchmark. | Provides a machine-readable dataset of harmful LLM behaviors that can be used as contextual evidence or as test targets in the LLM robustness assurance case. |
| `docLinks.ttl` | The report as a `gsn:Artefact`, and one `gsnaug:ArtefactPart` for each marked passage of `documents/report.md`. The `gsnaug:tag` of a part is the key of its marker. | Links each element of the car case to its passage. A context or a solution has `gsn:refersTo`, and each other element has `gsnaug:linksTo`. The bridge between the graph and the document reads these links. |
| `example_python_code.ttl` | The code file as a `gsn:Artefact` and a `schema:SoftwareSourceCode`, and one `gsnaug:ArtefactPart` for one function. | Gives the code pane the path, the language and the function for a solution that refers to the part. |
| `example_checklist.ttl` | A `wb:done` value for goals and solutions of the LLM case. | Holds the state of the checklist pane. |
| `asce.ttl` | Classes and properties for the content of an ASCE file: `asce:Node`, `asce:Link`, `asce:View`, and properties such as `asce:type` and `asce:userTitle`. | Gives the terms of the Turtle text that the converter pane writes. |
| `asce_ontogsn_mapping.ttl` | Classes such as `asce_m:GoalNode`, each one defined as an `asce:Node` with one value of `asce:type`. | Maps the node types of ASCE to the classes of OntoGSN. |

The store loads eight of the files, as `PATHS` in `core/rdf/config.js` lists them. It does not load `harmbench_targets_text.ttl`, `asce.ttl` and `asce_ontogsn_mapping.ttl`.

## Vocabularies

| Prefix | Namespace | Use |
| :--- | :--- | :--- |
| `gsn:` | `https://w3id.org/OntoGSN/ontology#` | OntoGSN-Main. The store loads `ontogsn.ttl`. |
| `gsnaug:` | `https://w3id.org/OntoGSN/augmentation#` | OntoGSN Augmentation. The data uses `ArtefactPart`, `partOf`, `tag` and `linksTo`. The store does not load the Augmentation ontology. |
| `schema:` | `http://schema.org/` | Identifiers, paths (`contentUrl` for a document, `url` for a code file), the car model. |
| `wb:` | `https://w3id.org/OntoGSN/workbench#` | Terms of the Workbench that no ontology has: `wb:done` for the checklist. The example case also uses `wb:WebApp` and `wb:addressedBy`. The orchestrator pane uses `wb:hasTestCase`, and `wb:orchestrator` is the name of its graph. |
| `case:`, `ex:`, `py:` | `https://w3id.org/OntoGSN/cases/ACT-FAST-robust-llm#`, `https://example.org/car-demo#`, `https://example.org/python-code#` | The individuals of the example data. `ex:` also holds the terms of the car model. |
| `did:` | `http://www.fortiss-demo.org/ontologies/defence-in-depth/` | The layers of `defence_in_depth.ttl`. |
| `asce:`, `asce_m:` | `https://fortiss.github.io/OntoGSN/ontology/asce#`, `https://fortiss.github.io/OntoGSN/ontology/asce_mappings#` | The terms of `asce.ttl` and of `asce_ontogsn_mapping.ttl`. |
