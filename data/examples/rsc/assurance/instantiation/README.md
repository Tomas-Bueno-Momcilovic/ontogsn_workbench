# How the template of the example case is instantiated

A spec in this folder instantiates a pattern under one element of the case.
The build expands it in memory and writes the slice to
`assurance/built/instantiation-<name>.ttl`. Nothing goes back into
`assurance/argument/`. The report is
`python tools/builder/example.py instantiate`. To refresh the rows and
the selections together, run `python tools/builder/example.py instantiate --fetch`.

The example is in two places. The argument, the pattern (`process/audit-pattern.ttl`), the
domain ontologies (`kg/`) and the evidence files (`files/`) are in `examples/rsc/` of a
clone of the Assurance Case Hub. This folder is in the Workbench. `tools/builder/example.py`
joins the two in one root, and the paths in this file start at that root. Run the commands
from the root of the Workbench. `tools/builder/README.md` describes the builder.

## Files

| File | What it is | Who writes it |
| --- | --- | --- |
| `<name>.json` | The spec: the pattern (`"pattern"`, for RSC `process/audit-pattern.ttl`), the anchor (`S0`, the case element that the top claim hangs from), one knowledge-graph class per placeholder, `ids`, `leave`, `challengers`, `references`, the endpoint, and the words, tags and artefacts that the pattern does not give | by hand |
| `RQ-RSC-<name>_rows.rq`, `<name>.rows.json` | The row query, one row per combination of values, and its rows | the query by hand, the rows by `instantiate --fetch` (from the endpoint of the spec, for RSC the folder `kg/nf`) or by hand |
| `<name>.<variable>.labels.json` | The words of a variable's values. `rsc.evidence.labels.json` gives each control file a short noun phrase, the statement of its solutions, with the file name beside it. The three label files of the example are in the clone of the Hub (`examples/rsc/assurance/instantiation/`), because the play of its runner reads them too | by hand, or a session when asked |
| `RQ-RSC-<name>_<selection>.rq`, `<name>.<selection>.rows.json` | One selection that the instances come from (cycles, software, controls per audit), and its result with the time it ran | the query by hand, the result by `instantiate --fetch` (`--references` for the selections alone) |

The file name of a query is its ID, in the form of the Hub (`RQ-RSC-<slug>`). In the ID,
each hyphen or dot of `<name>` becomes an underscore. The data files keep the
name of the spec. A new query also needs a row in
`data/examples/rsc/registry.csv`.

## Expansion

- A template element is `gsn:uninstantiated` and carries placeholders
  (`<audit>`, `<cycle>`, `<software>`, `<control>`, `<evidence>`). Its
  relationships carry multiplicities ("1..N cycles").
- The placeholders of an element are its variables. A new variable splits the
  parent's rows into one instance per distinct value. An element without a new
  variable is instantiated once, with its parent's binding. A placeholder that
  no variable binds yields nothing.
- An element on a `gsn:multiple` or `gsn:optional` relationship without a new
  variable exists only for what it holds. If nothing is instantiated under it,
  it is not made.
- Only the placeholders in its own words and id bind a context or an artefact.
  Instances whose words agree share one context: `RSC.2025.C1.1.CHG01`
  (`<a>.<cy>.C1.1.<ct>`) is cited by the CHG-01 claim of Ledgerline and of
  Quillmark in 2025.
- A hidden variable (`"with": "control", "in_id": false`) is bound at the level
  of another variable, enters no words, and gets its own data reference.
  `area` rides with the control. `test` rides with the evidence and is in the id.
- A collected variable (`"collect": "control"`) never splits an element. The
  control goal gets one data reference per procedure among its rows, and a
  solution gets the one behind it. `procedure` is the join point of the
  connections.
- `statements` gives the instances of a pattern element other words than the
  pattern's statement. There, a placeholder `<name>_<field>` stands for that
  column of the value. `rsc.json` names each control this way:
  `<control> (<control_name>)` gives "CHG-02 (Emergency changes)".
- `leave` names the pattern elements that the spec does not instantiate, and
  why. `rsc.json` leaves none.
- Where the data has issues and responses, as it has here, `challengers`
  instantiates that branch. For the issue goal it names the variable that makes
  the instances (`"by": ["issue"]`), the `issue_target` column that picks one
  of the pattern's targets (the claim, the solution, or the link between them),
  and the words per target. Nothing else reads `gsn:choice`.
- A challenger that the pattern also supports (the response goal) is made where
  it is supported. It challenges the instances of its target whose values agree
  with its own. An optional context whose words need a value that its owner
  does not bind (the justification `<response>`) takes it from the owner's rows.

## Ids

- A template id carries placeholders, audit and cycle first, because they
  stand for modules. The longest is `<a>.<cy>.G1.1.<s>.<ct>_<i>.<r>` (the
  "Audit Pattern" sheet of the drawing). The spec's `ids` maps `<a>` audit,
  `<cy>` cycle, `<s>` software, `<ct>` control, `<e>` evidence, `<i>` issue and
  `<r>` response. The variables in an id bind the element as its words do.
- An instance id is the template id with each placeholder replaced by the key
  of its value: `RSC.2025.G1.1.Ledgerline.CHG01`. The runner makes the same
  ids. A hidden variable in the id follows its value's key (`<e>` is
  `678c4cbe-DnI`, the file and the test).
- A response id names the claim whose issue it answers
  (`RSC.2025.G1.1.Quillmark.IAM03_I1.R1`), but it hangs under the one issue
  collector of the cycle, `<a>.<cy>.G1.1.0`.
- A template id without placeholders (an artefact the spec names, `Ev`) gets
  the keys after it: `Ev.678c4cbe`.
- A `<name>_key` column gives the key of a value: `RSC` for the audit, `DnI`
  and `ToE` for the tests, the first eight hex digits of a file hash. Without
  one, the local name is reduced. Two values that reduce to one id stop the
  build.
- An instance IRI is the case namespace and the id
  (`rsc:RSC_2025_G1_1_Ledgerline_CHG01`). A pattern IRI writes each placeholder
  as its name (`aud:a_cy_G1_1_s_ct`). Only the case reader accepts a template
  id with placeholders (`config.TEMPLATE_ID_SHAPE`). An instance never carries
  one.

## What an instance carries

- One `gsn:InstantiationDataReference` per distinct (placeholder, value),
  attached to every instance bound to it, with `hub:dataItem` (the
  knowledge-graph item) and `hub:dataClass` (its class).
- `hub:instantiates` its pattern element and `gsn:instantiationOf` the pattern
  argument. The model marks it as an instance of a pattern element, not of a
  case element with the same id. The RSC instances form `Arg-RSC` in `M-RSC`.
- Instances are declared elements. Their ids stay stable as long as the
  data does.
- The data selections hang on `RSC:IDR.cycles` (on `RSC.S1`),
  `RSC:IDR.software` (on each cycle goal) and `RSC:IDR.controls` (on each
  `<a>.<cy>.S1.1.<s>`). Each data reference refers to an artefact
  (`RSC:Ev.cycles` and so on) that holds the selection as a table, generated
  with its query as mechanism `M-<name>-<selection>`. Only the data reference
  refers to the selection, never the element.
- The built case lists the data references of an element with the element
  (`idrs`), each with the artefact that it refers to. `hub:selects` lists the
  variables of its selection.

## The RSC instance

- One goal per audit (`RSC.G1`), per cycle, per software and per control.
- The two tests of a control are not claims. Each file that grounds a test is
  one solution (`RSC.2025.Sn1.1.Ledgerline.CHG01.678c4cbe-DnI`), tagged with
  the test (`gsnaug:tag "Design & Implementation"`), with its statement from
  the labels file.
- A file that several claims use is one artefact (`Ev.678c4cbe`), labeled with
  the file name, with `hub:location`, `gsnaug:generatedBy`, `dcterms:created`
  and `gsnaug:storedIn`. The control goal is tagged with its audit area.
