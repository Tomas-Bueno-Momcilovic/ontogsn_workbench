#!/usr/bin/env python3
"""Selftest for the builder: the build, the lock, the instantiation, the
connections and the public example.

Runs against a throwaway fixture root with a small OntoGSN case of its own.
It also reads the public example and builds a copy of it. It reads no other
case. No fixture file survives. It needs a clone of the Assurance Case Hub
(hub_clone.py).

    python tools/builder/selftest.py
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hub_clone  # noqa: E402  (the clone of the Hub, on the module path)

#: The root of the clone of the Hub.
ROOT = Path(hub_clone.HUB)

from app import hublib  # noqa: E402
from builder import audits, case  # noqa: E402

PASS = FAIL = 0


def ok(cond, label):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  ok    %s" % label)
    else:
        FAIL += 1
        print("  FAIL  %s" % label)


PREFIXES = """\
@prefix fc:     <https://w3id.org/OntoGSN/example/fixture#> .
@prefix gsn:    <https://w3id.org/OntoGSN/ontology#> .
@prefix hub:    <https://w3id.org/OntoGSN/hub#> .
@prefix rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs:   <http://www.w3.org/2000/01/rdf-schema#> .
@prefix schema: <http://schema.org/> .
@prefix terms:  <http://purl.org/dc/terms/> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .
"""

#: A small case with one of everything the model has to get right: a truth
#: value, an undeveloped goal, a template placeholder, a live objection, an
#: objection rebutted from inside the argument, a shared solution, an artefact,
#: an instantiation data reference and a relationship with a multiplicity.
CASE_TTL = PREFIXES + """
fc:AC1 a gsn:AssuranceCase ; schema:identifier "AC1" ;
    rdfs:label "Fixture case"@en ; gsn:statement "The fixture holds." ;
    gsn:contains fc:Arg1 , fc:Ev1 .
fc:M1 a gsn:Module ; schema:identifier "M1" ; rdfs:label "Module one"@en ;
    gsn:statement "The one module." ; gsn:contract false ; gsn:contains fc:Arg1 .
fc:Arg1 a gsn:Argument ; schema:identifier "Arg1" ; rdfs:label "The argument"@en ;
    gsn:statement "Argument over the parts." ; gsn:argumentType "risk" ;
    gsn:contains fc:G1 , fc:C1 , fc:S1 , fc:G1_1 , fc:G1_2 , fc:G1_3 , fc:G1_4 , fc:G1_5 ,
                 fc:Sn2 , fc:Sn3 , fc:D1 , fc:D2 , fc:SnD , fc:Sn5 .

fc:G1 a gsn:Goal ; schema:identifier "G1" ; gsn:statement "The system is acceptably safe" ;
    gsn:top true ; gsn:supportedBy fc:S1 ; gsn:inContextOf fc:C1 .
fc:C1 a gsn:Context ; schema:identifier "C1" ; gsn:statement "The system description" .
fc:S1 a gsn:Strategy ; schema:identifier "S1" ; gsn:statement "Argument over the parts" ;
    gsn:supportedBy fc:G1_1 , fc:G1_2 , fc:G1_3 , fc:G1_4 , fc:G1_5 .
fc:G1_1 a gsn:Goal ; schema:identifier "G1.1" ; gsn:statement "Part one is established" ;
    gsn:true true ; gsn:supportedBy fc:Sn3 .
fc:G1_2 a gsn:Goal ; schema:identifier "G1.2" ; gsn:statement "Part two holds" ;
    gsn:supportedBy fc:Sn2 .
fc:G1_3 a gsn:Goal ; schema:identifier "G1.3" ; gsn:statement "<part> passed the <year> check" ;
    gsn:uninstantiated true ; gsn:supportedBy fc:Sn2 .
fc:G1_4 a gsn:Goal ; schema:identifier "G1.4" ; gsn:statement "Part four is argued nowhere yet" .
fc:G1_5 a gsn:Goal ; schema:identifier "G1.5" ; gsn:statement "Issue one has been addressed" ;
    gsn:true true ; gsn:supportedBy fc:Sn5 ; gsn:challenges fc:SnD .
fc:Sn2 a gsn:Solution ; schema:identifier "Sn2" ; gsn:statement "The shared evidence file" ;
    gsn:refersTo fc:Ev1 .
fc:Sn3 a gsn:Solution ; schema:identifier "Sn3" ; gsn:statement "The part-one report" ;
    gsn:true true .
fc:Sn5 a gsn:Solution ; schema:identifier "Sn5" ; gsn:statement "The issue log" ;
    gsn:true true .
fc:D1 a gsn:Goal ; schema:identifier "D1" ; gsn:statement "Issues were raised with part one" ;
    gsn:supportedBy fc:SnD ; gsn:challenges fc:G1_1 .
fc:D2 a gsn:Goal ; schema:identifier "D2" ; gsn:statement "Issues were raised with part two" ;
    gsn:challenges fc:G1_2 .
fc:SnD a gsn:Solution ; schema:identifier "SnD" ; gsn:statement "The auditor's comment" .
fc:Ev1 a gsn:Artefact ; schema:identifier "Ev1" ; rdfs:label "evidence.pdf"@en .
fc:IDR1 a gsn:InstantiationDataReference ; schema:identifier "IDR1" ;
    rdfs:label "<catalogue_<year>.xlsx>"@en ; gsn:refersTo fc:Ev1 ; gsn:attachedTo fc:G1_3 .
fc:R1 a gsn:Relationship ; schema:identifier "R-S1-G1.3" ;
    rdf:subject fc:S1 ; rdf:predicate gsn:supportedBy ; rdf:object fc:G1_3 ;
    gsn:relationshipType "inferential" ; gsn:multiple true ;
    gsn:minCardinality "1"^^xsd:nonNegativeInteger ;
    rdfs:comment "Labelled \\"1..N parts\\" in the diagram."@en .
"""


def build_fixture(root: Path):
    (root / "assurance" / "argument").mkdir(parents=True)
    (root / "assurance" / "argument" / "fixture-case.ttl").write_text(CASE_TTL, encoding="utf-8")


def run_build(root, *extra):
    proc = subprocess.run(
        [sys.executable, str(HERE / "ac_build.py"),
         "--root", str(root), *extra],
        capture_output=True, text=True, cwd=str(ROOT))
    model = case.load_case(root) if proc.returncode == 0 else None
    return proc, model


# ----------------------------------------------------------------- the build

def build_tests(root):
    print("the build, over the fixture case")
    proc, m = run_build(root)
    ok(proc.returncode == 0, "the fixture case builds (%s)" % proc.stderr.strip()[:120])
    if m is None:
        return None
    n = m["nodes"]
    ok(n["D1"]["kind"] == "defeater" and "D1" in n["G1.1"].get("defeaters", []),
       "a goal that challenges and nothing supports is a defeater, hung off what it challenges")
    ok(n["G1.5"]["kind"] == "goal" and "G1.5" not in n["SnD"].get("defeaters", []),
       "a challenger the argument supports stays a goal")
    ok(n["D1"].get("cleared") is True and n["D1"].get("cleared_by") == ["G1.5"],
       "an objection whose evidence a satisfied claim rebuts is cleared")
    ok(not n["G1.1"].get("in_doubt"), "so the claim it challenged is not in doubt")
    ok(n["SnD"].get("in_doubt") is True,
       "while the rebutted evidence itself is in doubt - OntoGSN's rule for a true challenger")
    ok(n["D2"]["kind"] == "defeater" and not n["D2"].get("cleared"),
       "an objection nothing rebuts stands")
    ok(n["G1.2"].get("in_doubt") is True, "and puts its target in doubt")
    ok(n["G1.1"]["status"] == "sat", "gsn:true true reads as satisfied")
    ok(n["G1.4"].get("undeveloped") is True and n["G1.4"]["status"] == "na",
       "a goal with nothing under it is undeveloped")
    ok(n["S1"]["status"] == "sat" and n["G1"]["status"] == "sat",
       "the roll-up carries the decided children up and ignores the undecided ones")
    ok(not n["G1"].get("in_doubt"),
       "a doubt on a child without a truth value does not travel up")

    import rdflib
    g = rdflib.Graph()
    g.parse(str(root / "assurance" / "built" / "assurance-case.ttl"), format="turtle")
    GSN = rdflib.Namespace("https://w3id.org/OntoGSN/ontology#")
    FC = rdflib.Namespace("https://w3id.org/OntoGSN/example/fixture#")
    ok((FC.G1, GSN.true, rdflib.Literal(True)) in g,
       "the built Turtle asserts the resolved truth value on the root")
    ok((FC.G1_4, GSN.undeveloped, rdflib.Literal(True)) in g,
       "and marks the undeveloped goal")
    ok((FC.G1_2, GSN.inDoubt, rdflib.Literal(True)) in g, "and the doubt")

    # A broken edge is fatal, and nothing is written.
    bad = root / "assurance" / "argument" / "zz-broken.ttl"
    bad.write_text(PREFIXES + '\nfc:G9 a gsn:Goal ; schema:identifier "G9" ; '
                   'gsn:statement "x" ; gsn:supportedBy fc:Nowhere .\n', encoding="utf-8")
    before = (root / "assurance" / "built" / "assurance-case.js").read_bytes()
    proc3, _ = run_build(root)
    ok(proc3.returncode == 2 and "not a declared element" in proc3.stderr,
       "an edge to an undeclared element refuses the build")
    ok("previous case still stands" in proc3.stderr
       and (root / "assurance" / "built" / "assurance-case.js").read_bytes() == before,
       "and nothing was written")
    bad.write_text(PREFIXES + '\nfc:G9 a gsn:Goal ; schema:identifier "G1" ; '
                   'gsn:statement "x" .\n', encoding="utf-8")
    proc4, _ = run_build(root)
    ok(proc4.returncode == 2 and "two elements claim the id" in proc4.stderr,
       "two elements claiming one id refuse the build")
    bad.unlink()

    # A challenge to a relationship: OntoGSN's gsn:challenges ranges over
    # gsn:Relationship, so the build reads it, and rule RL-RSC-link_doubt puts the link
    # and the claim that relies on it in doubt while the challenge stands.
    link = root / "assurance" / "argument" / "zz-link.ttl"
    link_ttl = PREFIXES + """
fc:GL a gsn:Goal ; schema:identifier "GL" ; gsn:statement "The link claim holds" ;
    gsn:supportedBy fc:SnL .
fc:SnL a gsn:Solution ; schema:identifier "SnL" ; gsn:statement "The link log" ; gsn:true true .
fc:RL a gsn:Relationship ; schema:identifier "R-GL-supportedBy-SnL" ;
    rdf:subject fc:GL ; rdf:predicate gsn:supportedBy ; rdf:object fc:SnL ;
    gsn:relationshipType "evidential" .
fc:DL a gsn:Goal ; schema:identifier "DL" ; gsn:statement "The log does not show the claim" ;
    gsn:challenges fc:RL .
"""
    link.write_text(link_ttl, encoding="utf-8")
    proc6, m6 = run_build(root)
    ok(proc6.returncode == 0, "a challenge to a reified relationship builds (%s)" % proc6.stderr.strip()[:160])
    if m6 is not None:
        n6 = m6["nodes"]
        ok(n6["GL"]["status"] == "sat" and n6["GL"].get("in_doubt") is True
           and n6["GL"].get("links_in_doubt") == ["supportedBy:SnL"],
           "rule RL-RSC-link_doubt: the challenged link and the claim relying on it are in doubt")
        ok(not n6["SnL"].get("in_doubt"), "while the evidence itself is not")
        g6 = rdflib.Graph()
        g6.parse(str(root / "assurance" / "built" / "assurance-case.ttl"), format="turtle")
        ok((FC.RL, GSN.inDoubt, rdflib.Literal(True)) in g6,
           "the built Turtle marks the relationship gsn:inDoubt")
    link.write_text(link_ttl + """
fc:GA a gsn:Goal ; schema:identifier "GA" ; gsn:statement "The link objection was answered" ;
    gsn:supportedBy fc:SnA ; gsn:challenges fc:DL .
fc:SnA a gsn:Solution ; schema:identifier "SnA" ; gsn:statement "The answer" ; gsn:true true .
fc:S1 gsn:supportedBy fc:GA .
""", encoding="utf-8")
    proc7, m7 = run_build(root)
    ok(proc7.returncode == 0 and m7 is not None and m7["nodes"]["DL"].get("cleared")
       and not m7["nodes"]["GL"].get("in_doubt") and not m7["nodes"]["GL"].get("links_in_doubt"),
       "a cleared challenge to a link casts no doubt")
    link.unlink()
    run_build(root)
    return m


# ---------------------------------------------------------------- the lock
# ---------------------------------------------------------------- the CLI

def lock_tests(root):
    print("\nlock")
    with hublib.Lock(root):
        grabbed = []

        def try_lock():
            try:
                with hublib.Lock(root, timeout=0.3):
                    grabbed.append(True)
            except TimeoutError:
                grabbed.append(False)
        t = threading.Thread(target=try_lock)
        t.start()
        t.join()
        ok(grabbed == [False], "a held lock times out the second taker, loudly")
    with hublib.Lock(root, timeout=0.5):
        ok(True, "the lock is free again after release")


# ------------------------------------------------------------- instantiation

#: A template with one of everything the expansion has to get right: a
#: multiple level (years), a level with a default-valued variable and two
#: branches split by it (software vs. the system-wide `<software==general>`),
#: a maximum cardinality the data exceeds, a leaf with several instances per
#: parent (files), an optional branch and a dialectic challenger that both
#: depend on a variable no row binds (issues), a template IDR with a nested
#: placeholder, and a constant.
TEMPLATE_TTL = PREFIXES + """
fc:AC1 a gsn:AssuranceCase ; schema:identifier "AC1" ;
    rdfs:label "Template fixture"@en ; gsn:statement "The fixture holds." ;
    gsn:contains fc:ArgT , fc:ArgD .
fc:M1 a gsn:Module ; schema:identifier "M1" ; rdfs:label "Module one"@en ;
    gsn:statement "The one module." ; gsn:contract false ; gsn:contains fc:ArgT , fc:ArgD .
fc:ArgT a gsn:Argument , gsn:Template ; schema:identifier "ArgT" ; rdfs:label "The template"@en ;
    schema:description "One claim per year, software, control and file."@en ;
    gsn:statement "Argument over the audits." ; gsn:argumentType "risk" ;
    gsn:contains fc:G1 , fc:S1 , fc:G1_1 , fc:G1_1_X , fc:C1_1_X , fc:S1_1_X_1 , fc:G1_1_X_1_N ,
                 fc:Sn1_1_X_1_N , fc:G1_1_X_Y , fc:G1_1_X_Y_N , fc:C1_1_X_Y_N , fc:Sn1_1_X_Y_N ,
                 fc:G1_1_X_Y2 , fc:G1_1_X_Y2_Z2 , fc:Sn1_1_X_Y2_Z2 .
fc:ArgD a gsn:Argument , gsn:Template ; schema:identifier "ArgD" ; rdfs:label "The issues"@en ;
    schema:description "The dialectic half."@en ; gsn:statement "The issues." ;
    gsn:argumentType "dialectic" ; gsn:contains fc:G1_1_X_Y_N_D , fc:Sn1_1_X_Y_N_D .

fc:G1 a gsn:Goal ; schema:identifier "G1" ; gsn:statement "[Org] passes every audit" ;
    gsn:top true ; gsn:supportedBy fc:S1 .
fc:S1 a gsn:Strategy ; schema:identifier "S1" ; gsn:statement "Argument over the audits" ;
    gsn:supportedBy fc:G1_1 .
fc:G1_1 a gsn:Goal ; schema:identifier "G1.1" ; gsn:statement "[Org] passed all audits to date" ;
    gsn:uninstantiated true ; gsn:supportedBy fc:G1_1_X .
fc:G1_1_X a gsn:Goal ; schema:identifier "G1.1.X" ; rdfs:label "Goal G1.1.X"@en ;
    gsn:statement "[Org] passed the <year> audit" ; gsn:uninstantiated true ;
    gsn:supportedBy fc:S1_1_X_1 , fc:G1_1_X_Y , fc:G1_1_X_Y2 ; gsn:inContextOf fc:C1_1_X .
fc:C1_1_X a gsn:Context ; schema:identifier "C1.1.X" ; gsn:statement "<year> audit metadata" ;
    gsn:uninstantiated true .
fc:S1_1_X_1 a gsn:Strategy ; schema:identifier "S1.1.X.1" ;
    gsn:statement "Argument over the system-wide controls" ; gsn:uninstantiated true ;
    gsn:supportedBy fc:G1_1_X_1_N .
fc:G1_1_X_1_N a gsn:Goal ; schema:identifier "G1.1.X.1.N" ;
    gsn:statement "The system implements <ctrl> in <year>" ; gsn:uninstantiated true ;
    gsn:supportedBy fc:Sn1_1_X_1_N .
fc:Sn1_1_X_1_N a gsn:Solution ; schema:identifier "Sn1.1.X.1.N" ;
    gsn:statement "[<software==general> <ctrl> <file>] File" ; gsn:uninstantiated true ;
    gsn:refersTo fc:EvG .
fc:G1_1_X_Y a gsn:Goal ; schema:identifier "G1.1.X.Y" ;
    gsn:statement "<software> passed the <year> audit" ; gsn:uninstantiated true ;
    gsn:supportedBy fc:G1_1_X_Y_N .
fc:G1_1_X_Y_N a gsn:Goal ; schema:identifier "G1.1.X.Y.N" ;
    gsn:statement "<software> implements <ctrl> in <year>" ; gsn:uninstantiated true ;
    gsn:supportedBy fc:Sn1_1_X_Y_N ; gsn:inContextOf fc:C1_1_X_Y_N .
fc:C1_1_X_Y_N a gsn:Context ; schema:identifier "C1.1.X.Y.N" ; gsn:statement "<ctrl> description" ;
    gsn:uninstantiated true .
fc:Sn1_1_X_Y_N a gsn:Solution ; schema:identifier "Sn1.1.X.Y.N" ;
    gsn:statement "[<software> <ctrl> <file>] File" ; gsn:uninstantiated true ; gsn:refersTo fc:EvS .
fc:G1_1_X_Y2 a gsn:Goal ; schema:identifier "G1.1.X.Y2" ;
    gsn:statement "All issues raised have been addressed" ; gsn:uninstantiated true ;
    gsn:supportedBy fc:G1_1_X_Y2_Z2 .
fc:G1_1_X_Y2_Z2 a gsn:Goal ; schema:identifier "G1.1.X.Y2.Z2" ;
    gsn:statement "Issue <issue> has been addressed" ; gsn:uninstantiated true ;
    gsn:supportedBy fc:Sn1_1_X_Y2_Z2 .
fc:Sn1_1_X_Y2_Z2 a gsn:Solution ; schema:identifier "Sn1.1.X.Y2.Z2" ; gsn:statement "<issue> logs" ;
    gsn:uninstantiated true .
fc:G1_1_X_Y_N_D a gsn:Goal ; schema:identifier "G1.1.X.Y.N.D" ;
    gsn:statement "Issues were raised with [<software> <ctrl> <file>] file" ;
    gsn:uninstantiated true ; gsn:supportedBy fc:Sn1_1_X_Y_N_D ; gsn:challenges fc:Sn1_1_X_Y_N .
fc:Sn1_1_X_Y_N_D a gsn:Solution ; schema:identifier "Sn1.1.X.Y.N.D" ; gsn:statement "<issue> comment" ;
    gsn:uninstantiated true .
fc:EvG a gsn:Artefact ; schema:identifier "EvG" ; rdfs:label "[<software==general> <ctrl> <file>] File"@en .
fc:EvS a gsn:Artefact ; schema:identifier "EvS" ; rdfs:label "[<software> <ctrl> <file>] File"@en .
fc:EvCat a gsn:Artefact ; schema:identifier "EvCat" ; rdfs:label "<catalogue_<year>.xlsx>"@en .
fc:EvYears a gsn:Artefact ; schema:identifier "EvYears" ; rdfs:label "The audited years"@en .
fc:IDR2 a gsn:InstantiationDataReference ; schema:identifier "IDR2" ;
    rdfs:label "the audited years"@en ; gsn:refersTo fc:EvYears ; gsn:attachedTo fc:G1_1_X .
fc:IDR1 a gsn:InstantiationDataReference ; schema:identifier "IDR1" ;
    rdfs:label "<catalogue_<year>.xlsx>"@en ; gsn:refersTo fc:EvCat ; gsn:attachedTo fc:G1_1_X .
fc:R1 a gsn:Relationship ; schema:identifier "R-G1.1-G1.1.X" ; rdf:subject fc:G1_1 ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:G1_1_X ; gsn:relationshipType "inferential" ;
    gsn:multiple true ; gsn:minCardinality "1"^^xsd:nonNegativeInteger .
fc:R2 a gsn:Relationship ; schema:identifier "R-G1.1.X-G1.1.X.Y" ; rdf:subject fc:G1_1_X ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:G1_1_X_Y ; gsn:relationshipType "inferential" ;
    gsn:multiple true ; gsn:minCardinality "1"^^xsd:nonNegativeInteger .
fc:R3 a gsn:Relationship ; schema:identifier "R-G1.1.X-G1.1.X.Y2" ; rdf:subject fc:G1_1_X ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:G1_1_X_Y2 ; gsn:relationshipType "inferential" ;
    gsn:optional true .
fc:R4 a gsn:Relationship ; schema:identifier "R-G1.1.X.Y-G1.1.X.Y.N" ; rdf:subject fc:G1_1_X_Y ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:G1_1_X_Y_N ; gsn:relationshipType "inferential" ;
    gsn:multiple true ; gsn:minCardinality "1"^^xsd:nonNegativeInteger ;
    gsn:maxCardinality "2"^^xsd:nonNegativeInteger .
fc:R5 a gsn:Relationship ; schema:identifier "R-G1.1.X.Y.N-Sn1.1.X.Y.N" ; rdf:subject fc:G1_1_X_Y_N ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:Sn1_1_X_Y_N ; gsn:relationshipType "evidential" ;
    gsn:multiple true ; gsn:minCardinality "1"^^xsd:nonNegativeInteger .
fc:R6 a gsn:Relationship ; schema:identifier "R-S1.1.X.1-G1.1.X.1.N" ; rdf:subject fc:S1_1_X_1 ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:G1_1_X_1_N ; gsn:relationshipType "inferential" ;
    gsn:multiple true ; gsn:minCardinality "1"^^xsd:nonNegativeInteger .
fc:R7 a gsn:Relationship ; schema:identifier "R-G1.1.X.1.N-Sn1.1.X.1.N" ; rdf:subject fc:G1_1_X_1_N ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:Sn1_1_X_1_N ; gsn:relationshipType "evidential" ;
    gsn:multiple true ; gsn:minCardinality "1"^^xsd:nonNegativeInteger .
fc:R8 a gsn:Relationship ; schema:identifier "R-G1.1.X.Y2-G1.1.X.Y2.Z2" ; rdf:subject fc:G1_1_X_Y2 ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:G1_1_X_Y2_Z2 ; gsn:relationshipType "inferential" ;
    gsn:multiple true ; gsn:minCardinality "0"^^xsd:nonNegativeInteger .
fc:R9 a gsn:Relationship ; schema:identifier "R-G1.1.X.Y.N.D-challenges-Sn1.1.X.Y.N" ;
    rdf:subject fc:G1_1_X_Y_N_D ; rdf:predicate gsn:challenges ; rdf:object fc:Sn1_1_X_Y_N ;
    gsn:relationshipType "dialectic" ; gsn:multiple true ; gsn:minCardinality "0"^^xsd:nonNegativeInteger .
fc:R10 a gsn:Relationship ; schema:identifier "R-G1.1.X.Y.N.D-Sn1.1.X.Y.N.D" ; rdf:subject fc:G1_1_X_Y_N_D ;
    rdf:predicate gsn:supportedBy ; rdf:object fc:Sn1_1_X_Y_N_D ; gsn:relationshipType "evidential" ;
    gsn:multiple true ; gsn:minCardinality "1"^^xsd:nonNegativeInteger .
"""

KG_NS = "http://example.org/kg#"

TEMPLATE_SPEC = {
    "template": "the fixture template",
    "anchor": "G1.1",
    "prefix": "T",
    "prefixes": {"kg": KG_NS},
    "variables": {
        "year": {"class": "rdf:Statement", "property": "kg:hasYear", "datatype": "xsd:gYear"},
        "software": {"class": "kg:Software", "default": "general"},
        "ctrl": {"class": "kg:Control"},
        "file": {"class": "kg:File", "evidence": True},
    },
    "where": {"S1.1.X.1": {"software": "general"},
              "G1.1.X.Y": {"software": {"not": "general"}}},
    "constants": {"[Org]": "Acme"},
    "references": {"EvYears": {"query": "RQ-RSC-t_years.rq", "label": "The audited years",
                               "about": "the years with an audit statement"}},
    "query": "RQ-RSC-t_rows.rq",
    "rows": "t.rows.json",
}
YEARS_QUERY = """
PREFIX kg:  <http://example.org/kg#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT DISTINCT ?year WHERE { ?s a rdf:Statement ; kg:hasYear ?year } ORDER BY ?year
"""

#: Seven rows: three controls of one software in 2024 (one over the template's
#: maximum of two), a system-wide control, and in 2025 one control under two
#: software products, one of them with two files.
TEMPLATE_ROWS = [
    {"year": "2024", "software": "App", "ctrl": "C1", "file": "F1"},
    {"year": "2024", "software": "App", "ctrl": "C2", "file": "F2"},
    {"year": "2024", "software": "App", "ctrl": "C3", "file": "F3"},
    {"year": "2024", "ctrl": "C9", "file": "F9"},
    {"year": "2025", "software": "App", "ctrl": "C1", "file": "F4"},
    {"year": "2025", "software": "Web", "ctrl": "C1", "file": "F5"},
    {"year": "2025", "software": "Web", "ctrl": "C1", "file": "F6"},
]
EXPECT_ELEMENTS = 24        # 2 years, 2 contexts, 1 general branch (3), 3 software, 5 controls, 3 control contexts (shared: bound by <ctrl> alone), 6 files
EXPECT_ARTEFACTS = 9        # 2 catalogues, 1 general file, 6 files
EXPECT_IDRS = 18            # 2 catalogue references + 1 shared years reference + 2 years, 2 software, 4 controls, 7 files

#: The same facts as a knowledge graph in the shape the RSC spec reads.
KG_TTL = """
@prefix kg:  <http://example.org/kg#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
kg:App a kg:Software . kg:Web a kg:Software .
kg:C1 a kg:Control ; kg:implementedBy kg:P1 , kg:P1w .
kg:C2 a kg:Control ; kg:implementedBy kg:P2 .
kg:C3 a kg:Control ; kg:implementedBy kg:P3 .
kg:C9 a kg:Control ; kg:implementedBy kg:P9 .
kg:P1 a kg:Procedure ; kg:controls kg:App ; kg:groundedBy kg:F1 , kg:F4 .
kg:P1w a kg:Procedure ; kg:controls kg:Web ; kg:groundedBy kg:F5 , kg:F6 .
kg:P2 a kg:Procedure ; kg:controls kg:App ; kg:groundedBy kg:F2 .
kg:P3 a kg:Procedure ; kg:controls kg:App ; kg:groundedBy kg:F3 .
kg:P9 a kg:Procedure ; kg:groundedBy kg:F9 .
kg:F1 a kg:File ; kg:hasYear "2024"^^xsd:gYear . kg:F2 a kg:File ; kg:hasYear "2024"^^xsd:gYear .
kg:F3 a kg:File ; kg:hasYear "2024"^^xsd:gYear . kg:F9 a kg:File ; kg:hasYear "2024"^^xsd:gYear .
kg:F4 a kg:File ; kg:hasYear "2025"^^xsd:gYear . kg:F5 a kg:File ; kg:hasYear "2025"^^xsd:gYear .
kg:F6 a kg:File ; kg:hasYear "2025"^^xsd:gYear .
kg:St1 a rdf:Statement ; rdf:subject kg:P1 ; kg:hasYear "2024"^^xsd:gYear .
kg:St2 a rdf:Statement ; rdf:subject kg:P1 ; kg:hasYear "2025"^^xsd:gYear .
kg:St3 a rdf:Statement ; rdf:subject kg:P1w ; kg:hasYear "2025"^^xsd:gYear .
kg:St4 a rdf:Statement ; rdf:subject kg:P2 ; kg:hasYear "2024"^^xsd:gYear .
kg:St5 a rdf:Statement ; rdf:subject kg:P3 ; kg:hasYear "2024"^^xsd:gYear .
kg:St6 a rdf:Statement ; rdf:subject kg:P9 ; kg:hasYear "2024"^^xsd:gYear .
"""

KG_QUERY = """
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX kg:  <http://example.org/kg#>
SELECT DISTINCT ?ctrl ?software ?file ?year WHERE {
  ?ctrl a kg:Control ; kg:implementedBy ?p .
  OPTIONAL { ?p kg:controls ?software . }
  ?st a rdf:Statement ; rdf:subject ?p ; kg:hasYear ?year .
  ?p kg:groundedBy ?file . ?file kg:hasYear ?fy .
  FILTER ( STR(?fy) = STR(?year) )
} ORDER BY ?year ?software ?ctrl ?file
"""


def _sparql_json(rows):
    """TEMPLATE_ROWS as a SPARQL JSON results document with IRI cells."""
    def cell(var, v):
        if var == "year":
            return {"type": "literal", "value": v,
                    "datatype": "http://www.w3.org/2001/XMLSchema#gYear"}
        return {"type": "uri", "value": KG_NS + v}
    return {"head": {"vars": ["ctrl", "software", "file", "year"]},
            "results": {"bindings": [{k: cell(k, v) for k, v in r.items()} for r in rows]}}


def instantiation_tests():
    """The template instantiation: the expansion rules, the data references,
    the refusals, the build and the rows from a knowledge graph."""
    from builder import instantiate, source
    import ac_instantiate

    print("\nthe template instantiation")
    root = Path(tempfile.mkdtemp(prefix="hubinst-"))
    stub = None
    try:
        (root / "assurance" / "argument").mkdir(parents=True)
        (root / "assurance" / "instantiation").mkdir()
        (root / "assurance" / "argument" / "template.ttl").write_text(TEMPLATE_TTL, encoding="utf-8")
        inst_dir = root / "assurance" / "instantiation"
        spec_path = inst_dir / "t.json"
        spec_path.write_text(json.dumps(TEMPLATE_SPEC, indent=1), encoding="utf-8")
        (inst_dir / "t.rows.json").write_text(json.dumps(TEMPLATE_ROWS, indent=1), encoding="utf-8")
        (inst_dir / "RQ-RSC-t_rows.rq").write_text(KG_QUERY, encoding="utf-8")
        (inst_dir / "RQ-RSC-t_years.rq").write_text(YEARS_QUERY, encoding="utf-8")
        (inst_dir / "t.years.rows.json").write_text(
            json.dumps(dict(_sparql_json([{"year": "2024"}, {"year": "2025"}]), ran="2026-01-01T00:00:00")),
            encoding="utf-8")

        # -- the expansion ---------------------------------------------------
        declared = source.read_case(source.scan(str(root / "assurance" / "argument")))
        spec = instantiate.load_specs(str(inst_dir))[0]
        inst = instantiate.expand(declared, spec, instantiate.load_rows(spec))
        ok(len(inst.elements) == EXPECT_ELEMENTS,
           "7 rows expand to %d elements (want %d)" % (len(inst.elements), EXPECT_ELEMENTS))
        ok(len(inst.artefacts) == EXPECT_ARTEFACTS,
           "and %d artefacts (want %d)" % (len(inst.artefacts), EXPECT_ARTEFACTS))
        ok(len(inst.idrs) == EXPECT_IDRS,
           "and %d data references (want %d)" % (len(inst.idrs), EXPECT_IDRS))
        ok({"G1.1.X.2024", "G1.1.X.2025"} <= set(inst.elements),
           "the multiple level makes one instance per distinct year")
        ok(inst.elements["G1.1.X.2024"]["statement"] == "Acme passed the 2024 audit",
           "placeholders and constants are substituted (%r)"
           % inst.elements["G1.1.X.2024"]["statement"])
        ok("G1.1.X.Y.2024-App" in inst.elements and "G1.1.X.Y.2025-Web" in inst.elements
           and "G1.1.X.Y.2024-general" not in inst.elements,
           "the software branch takes the rows with a product and not the default")
        ok("S1.1.X.1.2024" in inst.elements and "S1.1.X.1.2025" not in inst.elements,
           "the system-wide branch exists only for the year that has such a control")
        gen = inst.elements.get("Sn1.1.X.1.N.2024-C9-F9") or {}
        ok(gen.get("statement") == "[general C9 F9] File",
           "a fixed placeholder (<software==general>) is written as its value and "
           "does not enter the id (%r)" % gen.get("statement"))
        ok({"Sn1.1.X.Y.N.2025-Web-C1-F5", "Sn1.1.X.Y.N.2025-Web-C1-F6"} <= set(inst.elements),
           "a control with two files gets two solutions")
        ok("C1.1.X.Y.N.C1" in inst.elements
           and any(o == "G1.1.X.Y.N.2024-App-C1" and c == "C1.1.X.Y.N.C1"
                   for o, c, _t in inst.context),
           "a context is bound by the placeholders in its own words, not its owner's")
        ok(len({o for o, c, _t in inst.context if c == "C1.1.X.Y.N.C1"}) >= 2
           and "C1.1.X.Y.N.2024-App-C1" not in inst.elements,
           "and the owners whose words agree share the one context")
        ok(not any(i.startswith("G1.1.X.Y2") for i in inst.elements),
           "an optional branch whose data is missing is left out")
        ok(not any(i.startswith("G1.1.X.Y.N.D") for i in inst.elements)
           and not inst.challenges,
           "a 0..N challenger with no issue data makes no objection")
        ok(any("allows at most 2" in n for n in inst.notes),
           "exceeding a maximum cardinality is said, not refused")
        ok(sum(1 for n in inst.notes if "<issue>" in n) == 2,
           "a placeholder no variable binds is said once per element")
        ok(not any("G1.1.X.Y.N.D" in n for n in inst.notes),
           "and the dropped challenger itself is not complained about")
        ok(("G1.1", "G1.1.X.2024", "inferential") in inst.support,
           "the first level hangs from the anchor with the template's relationship type")

        # -- the data references ---------------------------------------------
        f9 = inst.idrs.get("T:IDR.file.F9") or {}
        ok(f9.get("value") and f9["value"].iri == KG_NS + "F9"
           and f9.get("attached") == ["Sn1.1.X.1.N.2024-C9-F9"],
           "a value gets one reference, naming the knowledge-graph item, attached to "
           "every element bound to it")
        yr = inst.idrs.get("T:IDR.year.2024") or {}
        ok(yr.get("value") and yr["value"].literal == "2024"
           and "G1.1.X.2024" in yr.get("attached", []) and "C1.1.X.2024" in yr["attached"]
           and "Sn1.1.X.Y.N.2024-App-C1-F1" in yr["attached"],
           "a literal-valued variable is referenced as the literal, down to the leaves")
        ok("T:IDR.software.general" not in inst.idrs,
           "the default stand-in is not a data item and gets no reference")
        cat = inst.idrs.get("IDR1.2024") or {}
        ok(cat.get("label") == "<catalogue_2024.xlsx>" and cat.get("artefacts") == ["EvCat.2024"]
           and cat.get("attached") == ["G1.1.X.2024"],
           "the template's own reference is instantiated per year, nested placeholder filled")
        art = inst.artefacts.get("EvS.App-C1-F1") or {}
        ok(art.get("label") == "[App C1 F1] File" and art.get("items")
           and art["items"][0].iri == KG_NS + "F1",
           "an evidence artefact is instantiated, bound by its own words, and names the file it stands for")
        ok("EvS.2024-App-C1-F1" not in inst.artefacts,
           "and not by the year its owner binds, which its words leave out")
        shared = inst.idrs.get("IDR2.instance") or {}
        ok(shared.get("artefacts") == ["EvYears"]
           and sorted(shared.get("attached") or []) == ["G1.1.X.2024", "G1.1.X.2025"],
           "a template reference whose words name no placeholder is one instance, shared by every "
           "instance of its element, pointing at the artefact the case declares")
        try:
            instantiate.expand(declared, instantiate.Spec(str(spec_path), dict(
                TEMPLATE_SPEC, references={"Nope": {"query": "RQ-RSC-t_years.rq"}})), [])
            ok(False, "a reference to an artefact the case does not declare is refused")
        except instantiate.InstantiationError as exc:
            ok("does not declare" in str(exc), "a reference to an artefact the case does not declare is refused")

        # -- refusals -----------------------------------------------------------
        bad = [dict(r) for r in TEMPLATE_ROWS] + [
            {"year": "2024", "software": "App", "ctrl": "C-1", "file": "F7"},
            {"year": "2024", "software": "App", "ctrl": "C_1", "file": "F8"}]
        try:
            instantiate.expand(declared, spec, instantiate.normalize_rows(spec, bad))
            ok(False, "two values that reduce to one id are refused")
        except instantiate.InstantiationError as exc:
            ok("same id" in str(exc), "two values that reduce to one id are refused (%s)"
               % str(exc)[:80])
        try:
            instantiate.expand(declared, instantiate.Spec(str(spec_path),
                                                          dict(TEMPLATE_SPEC, anchor="G9")), [])
            ok(False, "an anchor the case lacks is refused")
        except instantiate.InstantiationError as exc:
            ok("anchor" in str(exc), "an anchor the case lacks is refused")
        try:
            instantiate.Spec(str(spec_path), dict(TEMPLATE_SPEC, where={"G1.1.X": {"nope": "x"}}))
            ok(False, "a where on an unknown variable is refused")
        except instantiate.InstantiationError:
            ok(True, "a where on an unknown variable is refused")

        # -- the build ------------------------------------------------------------
        proc_b, m = run_build(root)
        ok(proc_b.returncode == 0, "the template case builds with its instances (%s)"
           % (proc_b.stderr.strip() or proc_b.stdout.strip().splitlines()[-1])[:120])
        if m:
            nodes = m["nodes"]
            ok(sum(1 for x in nodes.values() if x.get("instantiates")) == EXPECT_ELEMENTS,
               "the built case holds the instances")
            ok(all(n.get("status") == "none" for n in nodes.values() if n.get("instantiates")
                   and n["kind"] == "goal"),
               "instances carry no verdict until the data gives one")
            ok(not any(n.get("in_doubt") for n in nodes.values()), "nothing is in doubt")

        def instances_built():
            nodes_ = (case.load_case(root) or {}).get("nodes") or {}
            return sum(1 for x in nodes_.values() if x.get("instantiates"))

        # -- the previous case stands when the instantiation is refused ---------
        spec_path.write_text(json.dumps(dict(TEMPLATE_SPEC, anchor="G9")), encoding="utf-8")
        proc_r, _m = run_build(root)
        ok(proc_r.returncode == 2 and "case refused" in proc_r.stderr
           and "anchor" in proc_r.stderr,
           "a broken spec refuses the build with the reason")
        ok(instances_built() == EXPECT_ELEMENTS, "and the previous case still stands")
        spec_path.write_text(json.dumps(TEMPLATE_SPEC, indent=1), encoding="utf-8")

        # -- no rows yet -----------------------------------------------------------
        (inst_dir / "t.rows.json").rename(inst_dir / "t.rows.bak")
        proc_n, m_n = run_build(root)
        ok(proc_n.returncode == 0 and m_n and instances_built() == 0
           and "no rows" in proc_n.stdout,
           "a spec without rows builds the template as it is, and says so")
        (inst_dir / "t.rows.bak").rename(inst_dir / "t.rows.json")

        # -- rows from a knowledge graph behind a SPARQL endpoint -----------------
        stub, url = _kg_endpoint(KG_TTL)
        res = ac_instantiate.fetch(str(root), endpoint=url, build=True)
        ok(res["fetched"] == {"t": 7} and res["references"] == {"t": {"EvYears": 2}}
           and res["build"] and res["build"][0] == 0,
           "the query over the knowledge graph yields the 7 rows and the reference, and the case rebuilds")
        rep = ac_instantiate.report(str(root))[0]
        ok(rep["elements"] == EXPECT_ELEMENTS and rep["idrs"] == EXPECT_IDRS,
           "the rows saved as the query returned them expand to the same case as the hand-written rows")
        try:
            ac_instantiate.fetch(str(root), ["t"], endpoint="http://127.0.0.1:1/sparql", build=False)
            ok(False, "an endpoint that does not answer is a refusal")
        except instantiate.InstantiationError as exc:
            ok("could not reach" in str(exc), "an endpoint that does not answer is a refusal")
    finally:
        if stub is not None:
            stub.shutdown()
        shutil.rmtree(root, ignore_errors=True)


# --------------------------------------------------------------- connections

#: The knowledge graph of the instantiation fixture, with what the connection
#: rules read: responsible persons, GRC statements (one rejected about a file,
#: one rejected about a claim with no file, one approved), a GRC team, and
#: the changes an evidence set retrieves and checks.
KG_CONNECT_TTL = KG_TTL + """
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
kg:Anna a kg:Person ; rdfs:label "Anna Owner"@en .
kg:Bob  a kg:Person ; rdfs:label "Bob Owner"@en .
kg:P1  kg:hasResponsiblePerson kg:Anna .
kg:P1w kg:hasResponsiblePerson kg:Bob .
kg:P2  kg:hasResponsiblePerson kg:Anna .
kg:GRC a kg:Team ; rdfs:label "GRC team"@en .
kg:Gina a kg:Person ; rdfs:label "Gina Reviewer"@en ; kg:memberOf kg:GRC .
kg:St1 rdf:predicate kg:groundedBy ; rdf:object kg:F1 ;
       kg:commentGRC "Please provide the signed version." ; kg:validationGRC "Reject" ;
       kg:reviewedBy kg:Gina ; kg:timestamp "2024-12-04T09:30:00Z"^^xsd:dateTime .
kg:St4 rdf:predicate kg:groundedBy ; rdf:object kg:NoFile ;
       kg:commentGRC "No evidence at all." ; kg:validationGRC "Rejected" ;
       kg:timestamp "2024-12-06T09:00:00Z"^^xsd:dateTime .
kg:St5 rdf:predicate kg:groundedBy ; rdf:object kg:F3 ;
       kg:commentGRC "Fine." ; kg:validationGRC "Approve" .
kg:Ch1 a kg:Change ; rdfs:label "Change 1" ; kg:repo kg:App ; kg:author kg:Anna ; kg:reviewedBy kg:Bob .
kg:Ch2 a kg:Change ; rdfs:label "Change 2" ; kg:repo kg:App ; kg:author kg:Anna .
kg:Ch3 a kg:Change ; rdfs:label "Change 3" ; kg:repo kg:App ; kg:author kg:Anna ; kg:reviewedBy kg:Anna .
"""

CONNECT_PREFIXES = """PREFIX gsn:     <https://w3id.org/OntoGSN/ontology#>
PREFIX gsnaug:  <https://w3id.org/OntoGSN/augmentation#>
PREFIX hub:     <https://w3id.org/OntoGSN/hub#>
PREFIX fc:      <https://w3id.org/OntoGSN/example/fixture#>
PREFIX kg:      <http://example.org/kg#>
PREFIX rdf:     <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:    <http://www.w3.org/2000/01/rdf-schema#>
PREFIX schema:  <http://schema.org/>
PREFIX dcterms: <http://purl.org/dc/terms/>
PREFIX prov:    <http://www.w3.org/ns/prov#>
"""

OWNERS_FETCH = CONNECT_PREFIXES + """
CONSTRUCT { ?p kg:hasResponsiblePerson ?person . ?person a prov:Agent ; rdfs:label ?name . }
WHERE { ?p a kg:Procedure ; kg:hasResponsiblePerson ?person . OPTIONAL { ?person rdfs:label ?name } }
"""
OWNERS_RULE = CONNECT_PREFIXES + """
CONSTRUCT { ?goal gsnaug:ownedBy ?person . ?person a prov:Agent ; rdfs:label ?name . }
WHERE {
  ?idr a gsn:InstantiationDataReference ; hub:placeholder "proc" ; hub:dataItem ?p ; gsn:attachedTo ?goal .
  ?goal a gsn:Goal .
  ?p kg:hasResponsiblePerson ?person . OPTIONAL { ?person rdfs:label ?name }
}
"""
GRC_FETCH = CONNECT_PREFIXES + """
CONSTRUCT {
  ?st a rdf:Statement ; rdf:subject ?p ; rdf:object ?o ; kg:commentGRC ?c ; kg:validationGRC ?v ;
      kg:reviewedBy ?r ; kg:timestamp ?ts .
  ?o a kg:File . ?r a prov:Agent ; rdfs:label ?rn ; kg:memberOf ?team .
  {{team}} a prov:Agent ; rdfs:label ?tl .
}
WHERE {
  { ?st a rdf:Statement ; rdf:subject ?p ; kg:commentGRC ?c .
    OPTIONAL { ?st rdf:object ?o . ?o a kg:File }
    OPTIONAL { ?st kg:validationGRC ?v } OPTIONAL { ?st kg:timestamp ?ts }
    OPTIONAL { ?st kg:reviewedBy ?r . OPTIONAL { ?r rdfs:label ?rn } OPTIONAL { ?r kg:memberOf ?team } } }
  UNION { {{team}} rdfs:label ?tl }
}
"""
GRC_RULE = CONNECT_PREFIXES + """
CONSTRUCT {
  ?issue a gsnaug:Issue ; schema:identifier ?id ; gsnaug:issueType gsnaug:revise ; gsnaug:raisedAgainst ?target ;
         gsnaug:raisedBy ?agent ; dcterms:created ?ts ; rdfs:label ?label ; gsn:statement ?label ;
         schema:description ?c ; gsnaug:linksTo ?st .
  ?agent a prov:Agent ; rdfs:label ?agentName .
}
WHERE {
  ?st a rdf:Statement ; rdf:subject ?p ; kg:commentGRC ?c ; kg:validationGRC ?v .
  FILTER ( REGEX(STR(?v), "reject", "i") )
  ?idr a gsn:InstantiationDataReference ; hub:placeholder "proc" ; hub:dataItem ?p ; gsn:attachedTo ?target .
  { ?st rdf:object ?file . ?file a kg:File . ?target a gsn:Solution .
    ?fidr a gsn:InstantiationDataReference ; hub:placeholder "file" ; hub:dataItem ?file ; gsn:attachedTo ?target . }
  UNION
  { ?target a gsn:Goal . FILTER NOT EXISTS { ?st rdf:object ?f . ?f a kg:File } }
  OPTIONAL { ?st kg:reviewedBy ?reviewer . ?reviewer kg:memberOf {{team}} . OPTIONAL { ?reviewer rdfs:label ?rname } }
  BIND ( COALESCE(?reviewer, {{team}}) AS ?agent )
  OPTIONAL { {{team}} rdfs:label ?teamName }
  BIND ( COALESCE(?rname, ?teamName) AS ?agentName )
  OPTIONAL { ?st kg:timestamp ?ts }
  BIND ( SUBSTR(MD5(CONCAT(STR(?st), "|", STR(?target))), 1, 8) AS ?h )
  BIND ( CONCAT("I-GRC-", ?h) AS ?id )
  BIND ( IRI(CONCAT(STR(fc:), "I_GRC_", ?h)) AS ?issue )
  BIND ( CONCAT("GRC rejected: ", STR(?c)) AS ?label )
}
"""
EV_ERM = CONNECT_PREFIXES + """
SELECT ?item ?title WHERE { ?item a kg:Change ; kg:repo kg:App ; rdfs:label ?title } ORDER BY ?item
"""
EV_EVM = CONNECT_PREFIXES + """
SELECT ?item ?title ?outcome WHERE {
  ?item a kg:Change ; kg:repo kg:App ; rdfs:label ?title ; kg:author ?a .
  BIND ( EXISTS { ?item kg:reviewedBy ?r . FILTER(?r != ?a) } AS ?outcome )
} ORDER BY ?item
"""
EV_EXISTS = CONNECT_PREFIXES + """
SELECT ?item ?title ?outcome WHERE {
  ?item a kg:Change ; kg:repo kg:App ; rdfs:label ?title .
  BIND ( BOUND(?title) AS ?outcome )
} ORDER BY ?item
"""


def _kg_endpoint(kg_text):
    """A SPARQL endpoint over one Turtle text: CONSTRUCT answers Turtle,
    SELECT answers SPARQL JSON -- what GraphDB does, for the tests."""
    from builder import kg_endpoint
    return kg_endpoint.serve(text=kg_text)


def connection_tests():
    """The connections: rules over the case joined with fetched facts, an
    evidence set with mechanisms, a tester's review, the augmentation's rules
    and the refusals."""
    import ac_connect

    print("\nthe connections to the knowledge graph")
    root = Path(tempfile.mkdtemp(prefix="hubconn-"))
    stub = None
    try:
        (root / "assurance" / "argument").mkdir(parents=True)
        (root / "assurance" / "instantiation").mkdir()
        (root / "assurance" / "connections").mkdir()
        (root / "assurance" / "argument" / "template.ttl").write_text(TEMPLATE_TTL, encoding="utf-8")
        spec = json.loads(json.dumps(TEMPLATE_SPEC))
        spec["variables"]["proc"] = {"class": "kg:Procedure", "with": "ctrl", "in_id": False}
        (root / "assurance" / "instantiation" / "t.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
        PROC = {("C1", "App"): "P1", ("C1", "Web"): "P1w", ("C2", "App"): "P2",
                ("C3", "App"): "P3", ("C9", None): "P9"}
        rows = [dict(r, proc=PROC[(r["ctrl"], r.get("software"))]) for r in TEMPLATE_ROWS]
        (root / "assurance" / "instantiation" / "t.rows.json").write_text(json.dumps(rows), encoding="utf-8")
        (root / "assurance" / "instantiation" / "RQ-RSC-t_years.rq").write_text(YEARS_QUERY, encoding="utf-8")
        stub, url = _kg_endpoint(KG_CONNECT_TTL)
        cdir = root / "assurance" / "connections"
        (cdir / "owners.json").write_text(json.dumps({
            "kind": "rule", "about": "who owns a claim", "prefixes": {"kg": KG_NS}}), encoding="utf-8")
        (cdir / "RQ-RSC-owners_fetch.rq").write_text(OWNERS_FETCH, encoding="utf-8")
        (cdir / "RL-RSC-owners.rq").write_text(OWNERS_RULE, encoding="utf-8")
        (cdir / "grc.json").write_text(json.dumps({
            "kind": "rule", "about": "rejected GRC statements", "prefixes": {"kg": KG_NS},
            "parameters": {"team": "kg:GRC"}}), encoding="utf-8")
        (cdir / "RQ-RSC-grc_fetch.rq").write_text(GRC_FETCH, encoding="utf-8")
        (cdir / "RL-RSC-grc.rq").write_text(GRC_RULE, encoding="utf-8")
        (cdir / "evidence.json").write_text(json.dumps({
            "kind": "evidence", "about": "the changes of App, reviewed by someone else",
            "prefixes": {"kg": KG_NS},
            "storage": {"id": "Store-kg", "label": "the fixture graph"},
            "mechanisms": {
                "script": {"kind": "retrieval", "label": "export.ps1", "path": "export.ps1", "automated": True},
                "erm": {"kind": "retrieval", "label": "the changes of App", "query": "RQ-RSC-evidence_erm.rq",
                        "automated": True, "instance": "item", "label_var": "title"},
                "evm": {"kind": "check", "decides": ["truth"], "label": "reviewed by someone else", "query": "RQ-RSC-evidence_evm.rq",
                        "automated": True, "instance": "item", "outcome": "outcome", "label_var": "title",
                        "issue": "{label} was not reviewed by someone other than its author"}},
            "targets": {"c1": {"match": {"ctrl": "C1", "software": "App", "year": "2024"},
                               "solution": {"id": "SnEV.2024-App-C1", "statement": "The changes of App: {items} checked"},
                               "artefact": {"id": "EvEV.2024-App-C1", "label": "Changes of App"},
                               "retrieval": ["script", "erm"], "check": ["evm"]}}}), encoding="utf-8")
        (cdir / "RQ-RSC-evidence_erm.rq").write_text(EV_ERM, encoding="utf-8")
        (cdir / "RQ-RSC-evidence_evm.rq").write_text(EV_EVM, encoding="utf-8")

        # -- a build with nothing fetched yet says so and stands --------------
        proc_b, m0 = run_build(root)
        reps0 = ac_connect.report(str(root)) if proc_b.returncode == 0 else []
        ok(proc_b.returncode == 0 and len(reps0) == 3,
           "a case with connections but no facts builds, and reports the three (%s)"
           % proc_b.stderr.strip()[:100])
        ok(reps0 and all(not r["fetched"] and r["notes"] for r in reps0),
           "and each says its facts or results are not fetched yet")

        # -- fetch from the knowledge graph, then build -------------------------
        res = ac_connect.fetch(str(root), endpoint=url, build=True)
        ok(res["build"] and res["build"][0] == 0, "the fetch writes the facts and the results, and the case rebuilds (%s)"
           % (res["build"] or ("", "", ""))[2][-120:])
        m = case.load_case(root) or {}
        nodes = m.get("nodes") or {}
        reps = {r["name"]: r for r in ac_connect.report(str(root))}
        g1 = nodes.get("G1.1.X.Y.N.2024-App-C1") or {}
        ok(reps["owners"]["owners"] == 4 and [o["label"] for o in g1.get("owners") or []] == ["Anna Owner"]
           and not (nodes.get("C1.1.X.Y.N.C1") or {}).get("owners"),
           "the ownership rule links the four claims with a responsible person to their owner, and only goals")
        issues = {k: n for k, n in nodes.items() if n.get("issue")}
        ok(reps["grc"]["issues"] == 2 and len(issues) == 4
           and all(n["kind"] == "defeater" and n["status"] == "sat" for n in issues.values()),
           "the GRC rule raises one issue per rejected statement, the evidence set two; "
           "revise_issue_challenges makes each a true goal that challenges: a defeater (%d)" % len(issues))
        grc_sol = nodes.get("Sn1.1.X.Y.N.2024-App-C1-F1") or {}
        ok(grc_sol.get("in_doubt") and any(c in issues for c in grc_sol.get("challenged_by") or []),
           "the rejected file puts the solution instantiated from it in doubt")
        g2 = nodes.get("G1.1.X.Y.N.2024-App-C2") or {}
        ok(g2.get("in_doubt") and any(c in issues for c in g2.get("defeaters") or []),
           "a rejection with no file puts the control claim in doubt")
        ok(any(n["id"].startswith("I-GRC") and n["issue"].get("raised_by_label") == "GRC team"
               for n in issues.values()),
           "a rejection without a named reviewer is raised by the team")
        ev = reps["evidence"]
        ok(ev["mechanisms"]["erm"]["rows"] == 3 and ev["mechanisms"]["evm"].get("true") == 1
           and ev["mechanisms"]["evm"].get("false") == 2 and ev["issues"] == 2,
           "the evidence set retrieved 3 items, checked 1 true and 2 false, and raised 2 issues")
        ok(g1.get("in_doubt") and len([d for d in g1.get("defeaters") or [] if d in issues]) == 2
           and "SnEV.2024-App-C1" in (g1.get("children") or []),
           "the claim gets the evidence solution under it and the two issues against it")
        sol = nodes.get("SnEV.2024-App-C1") or {}
        sol_parts = sol.get("artefacts") or [{}]
        ok(len(sol_parts) == 3 and all(p.get("part_of") == ["EvEV.2024-App-C1"] for p in sol_parts),
           "the solution refers to the parts alone, not to the artefact they are part of (%s)"
           % [p.get("id") for p in sol_parts])
        art = (sol_parts[0].get("wholes") or [{}])[0]
        evm = next((mm for mm in art.get("mechanisms") or [] if mm["id"] == "M-evidence-evm"), {})
        reps_ = evm.get("reports") or []
        ok(len(reps_) == 3 and all(r.get("over_part") for r in reps_)
           and sorted((r.get("conforms"), r.get("n_findings")) for r in reps_) == [(False, 1), (False, 1), (True, 0)]
           and sol.get("status") == "notsat",
           "the check leaves one report per part, two failing with one finding each, and "
           "rule RL-AUG-failing_report_refutes_solution makes the solution not true (%s)" % sol.get("status"))
        links = json.loads((root / "assurance" / "built" / "links.json").read_text(encoding="utf-8"))
        ok(links.get("hidden") == ["proc"] and len(links["goals"]) == 6,
           "links.json covers every claim bound to the hidden variable (%d)" % len(links["goals"]))
        proc_c, _m = run_build(root, "--check")
        ok(proc_c.returncode == 0, "and the case is SHACL-clean against the OntoGSN and augmentation shapes (%s)"
           % (proc_c.stdout.strip().splitlines() or [""])[-1][:100])

        # -- a tester's review overrides an evidence set's verdict ---------------
        # A second evidence set whose one automated check passes: its solution
        # is true by rule RL-AUG-conforming_report_confirms_solution. Then the tester reviews its manual mechanism
        # Not OK: the audit's failing report makes the solution not true by
        # RL-AUG-failing_report_refutes_solution, and the conforming value is retired from the evidence slice.
        (cdir / "manual.json").write_text(json.dumps({
            "kind": "evidence", "about": "the changes of App, read by a tester",
            "prefixes": {"kg": KG_NS},
            "storage": {"id": "Store-kg2", "label": "the fixture graph"},
            "mechanisms": {
                "erm": {"kind": "retrieval", "label": "the changes of App", "query": "RQ-RSC-manual_erm.rq",
                        "automated": True, "instance": "item", "label_var": "title"},
                "exists": {"kind": "check", "decides": "truth", "label": "the change has a title",
                           "query": "RQ-RSC-manual_exists.rq", "automated": True, "instance": "item",
                           "outcome": "outcome", "label_var": "title"},
                "reader": {"kind": "check", "decides": ["truth"], "label": "a tester reads the changes",
                           "automated": False}},
            "targets": {"c2": {"match": {"ctrl": "C2", "software": "App", "year": "2024"},
                               "solution": {"id": "SnMAN.2024-App-C2",
                                            "statement": "The changes of App, read: {items}"},
                               "artefact": {"id": "EvMAN.2024-App-C2", "label": "Changes of App, read"},
                               "retrieval": ["erm"], "check": ["exists", "reader"]}}}),
            encoding="utf-8")
        (cdir / "RQ-RSC-manual_erm.rq").write_text(EV_ERM, encoding="utf-8")
        (cdir / "RQ-RSC-manual_exists.rq").write_text(EV_EXISTS, encoding="utf-8")
        res = ac_connect.fetch(str(root), ["manual"], endpoint=url, build=True)
        m2 = case.load_case(root) or {}
        sol2 = (m2.get("nodes") or {}).get("SnMAN.2024-App-C2") or {}
        claim2 = (m2.get("nodes") or {}).get("G1.1.X.Y.N.2024-App-C2", {})
        open2 = claim2.get("open_evidence") or []
        ok(res["build"] and res["build"][0] == 0 and sol2.get("status") == "sat",
           "an evidence set whose checks all pass leaves a conforming report; RL-AUG-conforming_report_confirms_solution makes the "
           "solution true (%s)" % sol2.get("status"))
        # A claim rests on all its evidence: the claim's other solutions carry
        # no truth value yet, so it is not satisfied, and it names them.
        ok(open2 and claim2.get("status") == "none" and "SnMAN.2024-App-C2" not in open2,
           "and the claim is not satisfied while a solution under it has no truth value "
           "(%s, %d unjudged)" % (claim2.get("status"), len(open2)))
        audits.record_audit(root, {}, by="the hub")
        audits.set_audit_review(root, "M-manual-reader", "not-ok", note="the export is stale",
                                by="Dana Tester")
        proc_a, m3 = run_build(root)
        nodes3 = (m3 or {}).get("nodes") or {}
        sol3 = nodes3.get("SnMAN.2024-App-C2") or {}
        reader = next((mm for a in sol3.get("artefacts") or [] for mm in a.get("mechanisms") or []
                       if mm["id"] == "M-manual-reader"), {})
        ok(proc_a.returncode == 0 and sol3.get("status") == "notsat"
           and (reader.get("reports") or [{}])[0].get("conforms") is False
           and "the export is stale" in ((reader.get("reports") or [{}])[0].get("findings") or [{}])[0].get("message", ""),
           "a tester's Not OK is a failing report with the note as its finding, and RL-AUG-failing_report_refutes_solution makes "
           "the solution not true (%s)" % sol3.get("status"))
        import rdflib
        sg = rdflib.Graph()
        sg.parse(str(root / "assurance" / "built" / "connection-manual.ttl"), format="turtle")
        truths = [str(o) for o in sg.objects(rdflib.URIRef(sol3.get("iri", "")),
                                             rdflib.URIRef("https://w3id.org/OntoGSN/ontology#true"))]
        ok(truths == [] and nodes3.get("G1.1.X.Y.N.2024-App-C2", {}).get("status") == "notsat",
           "the evidence slice's conforming value is retired (%s), and the claim above follows" % truths)
        ok(any(n["id"].startswith("I-audit-M-manual-reader") for n in nodes3.values()),
           "and the review raises its revise issue against the claim")
        for name in ("manual.json", "RQ-RSC-manual_erm.rq", "RQ-RSC-manual_exists.rq", "manual.results.json"):
            (cdir / name).unlink(missing_ok=True)
        (root / "assurance" / "audits.json").unlink(missing_ok=True)
        run_build(root)

        # -- refusals ---------------------------------------------------------------
        (cdir / "bad.json").write_text(json.dumps({"kind": "evidence", "mechanisms": {},
                                                   "targets": {"x": {"match": {"ctrl": "C1"},
                                                                     "solution": {"id": "S.x"},
                                                                     "artefact": {"id": "E.x"},
                                                                     "check": ["nope"]}}}),
                                       encoding="utf-8")
        proc_r, _m = run_build(root)
        ok(proc_r.returncode == 2 and "case refused" in proc_r.stderr and "nope" in proc_r.stderr,
           "an evidence set naming an unknown mechanism refuses the build")
        (cdir / "bad.json").write_text(json.dumps({"kind": "evidence",
                                                   "mechanisms": {"m": {"kind": "check", "query": "x.rq"}},
                                                   "targets": {}}), encoding="utf-8")
        proc_r, _m = run_build(root)
        ok(proc_r.returncode == 2 and "says what it decides" in proc_r.stderr,
           "a check mechanism that does not say what it decides (gsnaug:decides) refuses the build")
        (cdir / "bad.json").unlink()
        (cdir / "RL-RSC-owners.rq").rename(cdir / "RL-RSC-owners.bak")
        proc_r, _m = run_build(root)
        ok(proc_r.returncode == 2 and "no rule query" in proc_r.stderr,
           "a rule without its query refuses the build")
        (cdir / "RL-RSC-owners.bak").rename(cdir / "RL-RSC-owners.rq")
        ok(sum(1 for n in ((case.load_case(root) or {}).get("nodes") or {}).values()
               if n.get("issue")) == 4,
           "and the previous case still stands")
    finally:
        if stub is not None:
            stub.shutdown()
        shutil.rmtree(root, ignore_errors=True)


def _load_js_case(path):
    """The payload of a built assurance-case.js (window.AC_CASE or AC_EXAMPLE)."""
    text = Path(path).read_text(encoding="utf-8")
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def _run_check(spec, key, graph):
    """One check of an evidence set, run now: its query over `graph`, the
    domain ontology that the spec names. Returns the number of rows, and of
    the rows that the check answers FALSE for. Nothing is written."""
    from ac.sparql_order import greedy_order
    m = spec.mechanisms[key]
    query = spec.substitute(spec.read(m.query_path, "query of mechanism %s" % key))
    with greedy_order():
        res = graph.query(query)
        cols = [str(v) for v in res.vars]
        rows = [{c: ("" if r[i] is None else str(r[i])) for i, c in enumerate(cols)} for r in res]
    true = sum(1 for r in rows if str(r.get(m.outcome, "")).strip().lower() in ("true", "1", "yes"))
    return len(rows), len(rows) - true


def example_tests():
    """The public example: that the committed build is current, and that its
    checks and files agree with what it records. The example is in two
    places (example.py), so the tests read a temporary root that joins them."""
    import example
    work = Path(tempfile.mkdtemp(prefix="builder-example-"))
    try:
        _example_tests(Path(example.assemble(str(work / "rsc"))))
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _example_tests(ex_root):
    from app import paths
    print("\nthe public example (examples/rsc of the Hub, data/examples/rsc of the Workbench)")
    built = ex_root / "assurance" / "built" / "assurance-case.js"
    if not built.exists():
        ok(False, "the example is built and committed (python tools/builder/example.py build)")
        return
    m = _load_js_case(built)
    nodes = m["nodes"]
    goals = [n for n in nodes.values() if n["kind"] == "goal"]
    ok(goals and all(n.get("status") == "sat" for n in goals) and nodes[m["root"]]["status"] == "sat",
       "every goal of the example and its root are satisfied")
    # The artefacts the solutions refer to, and the artefacts their parts
    # belong to (the first part carries that entry, as `wholes`).
    arts = [w for n in nodes.values() for a in (n.get("artefacts") or [])
            for w in [a] + (a.get("wholes") or [])]

    # Each spec reads one ontology folder, and no ontology imports another:
    # the ontologies meet only in the case.
    kg = ex_root / "kg"
    folders = {"kg/" + p.name for p in kg.iterdir() if p.is_dir()}
    ok(not any("owl:imports" in p.read_text(encoding="utf-8") for p in kg.rglob("*.ttl")),
       "no domain ontology imports another")
    eps = {}
    for f in list((ex_root / "assurance" / "connections").glob("*.json")) + \
            list((ex_root / "assurance" / "instantiation").glob("*.json")):
        if f.name.endswith((".results.json", ".rows.json")) or ".labels." in f.name:
            continue
        ep = json.loads(f.read_text(encoding="utf-8")).get("endpoint")
        if ep:
            eps[f.stem] = ep
    ok(eps and all(v in folders for v in eps.values()),
       "each spec reads one ontology folder under kg/ (%s)" % sorted(set(eps.values())))

    # The CHG-01 checks are executable: run now against their ontology, they give
    # the answers the committed results recorded.
    from builder import connect as _conn
    from builder import kg_endpoint
    spec_chg01 = next(s for s in _conn.load_specs(paths.at(paths.CONNECTIONS, ex_root))
                      if s.name == "four-eyes-ledgerline")
    res_chg01 = json.loads((ex_root / "assurance" / "connections" / "four-eyes-ledgerline.results.json").read_text(encoding="utf-8"))
    checks = [k for k, m in spec_chg01.mechanisms.items() if m.kind == "check"]
    ado = kg_endpoint.graph_of(str(ex_root / spec_chg01.endpoint))
    live = {k: _run_check(spec_chg01, k, ado) for k in checks}
    ok(checks and all(false == 0 and count == len(res_chg01["mechanisms"][k]["results"]["bindings"])
                      for k, (count, false) in live.items()),
       "the CHG-01 checks run live and agree with the committed results (%s)"
       % {k: (count - false, false) for k, (count, false) in live.items()})

    # Each artefact that carries a checksum names a file under the example's
    # root whose text (with LF line endings) has that SHA-256.
    import hashlib
    with_sum = {a["id"]: a for a in arts if a.get("sha256")}

    def _sum(path):
        return hashlib.sha256((ex_root / path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    ok(with_sum and all((a.get("locations") or [""])[0].startswith("files/")
                        and (ex_root / a["locations"][0]).is_file()
                        and _sum(a["locations"][0]) == a["sha256"]
                        for a in with_sum.values()),
       "the %d design files exist and match their checksums" % len(with_sum))

    # The committed build is current: a fresh build of a copy says the same.
    tmp = Path(tempfile.mkdtemp(prefix="hubexample-"))
    try:
        copy = tmp / "rsc"
        shutil.copytree(ex_root, copy, ignore=shutil.ignore_patterns("built", ".hub.lock*"))
        proc = subprocess.run([sys.executable, str(HERE / "ac_build.py"), "--root", str(copy),
                               "--js-global", "AC_EXAMPLE"],
                              capture_output=True, text=True, timeout=300)
        ok(proc.returncode == 0, "a fresh build of the example succeeds" +
           ("" if proc.returncode == 0 else ": " + proc.stderr[-300:]))
        if proc.returncode == 0:
            fresh = _load_js_case(copy / "assurance" / "built" / "assurance-case.js")

            def sig(model):
                out = {}
                for nid, n in model["nodes"].items():
                    reps = sorted((mm["id"], r.get("conforms"))
                                  for a in (n.get("artefacts") or [])
                                  for mm in (a.get("mechanisms") or [])
                                  for r in (mm.get("reports") or []))
                    out[nid] = (n.get("kind"), n.get("status"), n.get("statement"),
                                tuple(sorted(n.get("children") or [])), tuple(reps))
                return out
            a, b = sig(m), sig(fresh)
            diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
            ok(not diff, "the committed build matches a fresh one (ids, statuses, words, reports)" +
               ("" if not diff else ": rebuild with python tools/builder/example.py build; "
                "differs at %s" % diff[:5]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="hubtest-"))
    try:
        build_fixture(tmp)
        if build_tests(tmp) is None:
            print("\ncannot continue without a build")
            return 1
        lock_tests(tmp)
        instantiation_tests()
        connection_tests()
        example_tests()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n%d passed, %d failed" % (PASS, FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
