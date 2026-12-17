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
    └── rsc/                         that example: its sources, its recording and its built case
```

The file `rsc_assurance_case.json` is a built assurance case with fictional data: the Regulatory Software Controls audit of the company "N Financials". The builder writes it (`python tools/builder/example.py build`), and `panes/audit/README.md` describes its keys. Do not edit the file by hand.

The folder `rsc/` holds that example: the argument, the pattern, the domain ontologies, the evidence files, the instantiation, the connections, the reviews of the audit, the built case, the recording and the registry of the queries. `rsc/README.md` describes the example, and `tools/builder/README.md` describes the builder.

A path in the store is relative to this folder. For example, `schema:contentUrl "documents/report.md"` in `ontologies/example_ac.ttl` names the report.
