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
    ├── code_example.py              the code file of the Code tab
    ├── kettle.axml                  an example input for the Converter tab
    ├── rsc_assurance_case.json      the assurance case of the Audit tab
    └── rsc/                         the case files of that example, for the builder
```

The file `rsc_assurance_case.json` is a built assurance case with fictional data: the Regulatory Software Controls audit of the company "N Financials". The builder writes it (`python tools/builder/example.py build`), and `panes/audit/README.md` describes its keys. Do not edit the file by hand.

The folder `rsc/` holds what the builder reads and writes for that example: the instantiation, the connections, the reviews of the audit, the built case and the registry of the queries. The argument, the pattern and the domain ontologies of the example are in a clone of the Assurance Case Hub. `tools/builder/README.md` describes the two parts.

A path in the store is relative to this folder. For example, `schema:contentUrl "documents/report.md"` in `ontologies/example_ac.ttl` names the report.
