# Application Data

This directory contains the data assets for the OntoGSN frontend application. It includes the ontologies that define the data models, the SPARQL queries used to interact with the triplestore, and supporting markdown documents.

## File Tree

```
data/
├── ontologies/     the OntoGSN ontology, the example cases and the domain ontologies (see its README)
├── queries/        one SPARQL file for each query (see its README)
├── documents/
│   ├── welcome.md              the text of the Welcome tab
│   ├── report.md               the report of the car example, for the Document tab
│   ├── zastava101_photo.jpg    a picture in the report
│   └── zastava101_model.gif    a picture in the report
└── examples/
    ├── code_example.py         the code file of the Code tab
    └── kettle.axml             an example input for the Converter tab
```

A path in the store is relative to this folder. For example, `schema:contentUrl "documents/report.md"` in `ontologies/example_ac.ttl` names the report.
