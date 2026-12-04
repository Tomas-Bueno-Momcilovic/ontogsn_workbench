# -*- coding: utf-8 -*-
"""Run each query of the Workbench against its data, and compare the counts with a record.

    python tests/query_check.py            # compare, exit 1 on a difference
    python tests/query_check.py --update   # write the counts of this run to the record
    python tests/query_check.py -v         # show each query, not only the differences

The script loads the datasets that core/rdf/config.js names, in the same order and
with the same base IRIs, into an in-memory Oxigraph store. It then runs each file in
data/queries/. A read query gives a number of rows. An update gives the number of
triples that it adds and the number that it removes. Each query starts from the same store.

The record is tests/query_counts.json. An entry can hold three more keys:

    params   the text that replaces each parameter of a query template
    values   the row that replaces the example row in the first VALUES block of a query.
             A query of OntoGSN holds its parameters there, and the example row names
             elements of the OntoGSN example case.
    after    query files that run before the query, for a query that reads a changed store

A changed count is not always a defect. A change of the data or of a query changes a count.
Read the difference, and run the script with --update when the new count is correct.

    pip install pyoxigraph
"""
import argparse
import io
import json
import os
import re
import sys

import pyoxigraph as ox

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REPO, "data")
QUERIES = os.path.join(DATA, "queries")
CONFIG = os.path.join(REPO, "core", "rdf", "config.js")
RECORD = os.path.join(REPO, "tests", "query_counts.json")

# A Workbench query is a .sparql file. A query of OntoGSN keeps its OntoGSN name, a .rq file.
QUERY_EXTENSIONS = (".sparql", ".rq")

# The words that start a SPARQL update, as in core/rdf/sparql.js.
UPDATE_KEYWORDS = {"INSERT", "DELETE", "WITH", "LOAD", "CREATE", "DROP", "CLEAR", "COPY", "MOVE", "ADD"}

# The three parameter styles of the query templates.
PARAMETER = re.compile(r"\{\{(\w+)\}\}|__([A-Z][A-Z_]*)__|\$\{(\w+)\}")

# The first VALUES block of a query, with its row or rows.
VALUES_BLOCK = re.compile(r"(\bVALUES\s*(?:\([^)]*\)|\?\w+)\s*\{)[^}]*(\})")


def read_text(path):
    with io.open(path, encoding="utf-8-sig") as handle:
        return handle.read()


def datasets():
    """The (file, base IRI) pairs of DATASETS in config.js, in load order."""
    text = read_text(CONFIG)
    bases = dict(re.findall(r'export const BASE_(\w+)\s*=\s*"([^"]+)"', text))
    bases = {name.lower(): iri for name, iri in bases.items()}
    paths = dict(re.findall(r'(\w+)\s*:\s*"[^"]*?data/([^"]+\.ttl)"', text))
    pairs = re.findall(r"\{\s*path:\s*PATHS\.(\w+),\s*base:\s*BASES\.(\w+)\s*\}", text)
    if not pairs:
        sys.exit("No dataset found in %s. The script reads PATHS, BASES and DATASETS there." % CONFIG)
    found = []
    for path_key, base_key in pairs:
        if path_key not in paths or base_key not in bases:
            sys.exit("config.js names PATHS.%s or BASES.%s, and the script did not find it."
                     % (path_key, base_key))
        found.append((paths[path_key], bases[base_key]))
    return found


def load_store():
    store = ox.Store()
    for rel, base in datasets():
        with open(os.path.join(DATA, *rel.split("/")), "rb") as handle:
            store.load(handle.read(), format=ox.RdfFormat.TURTLE, base_iri=base)
    return store


def copy_of(dump):
    store = ox.Store()
    store.load(dump, format=ox.RdfFormat.N_QUADS)
    return store


def first_keyword(text):
    rest = text
    while True:
        rest = rest.lstrip()
        skip = (re.match(r"#[^\r\n]*", rest)
                or re.match(r"PREFIX\s+[^\s:<]*:\s*<[^>]*>", rest, re.I)
                or re.match(r"BASE\s*<[^>]*>", rest, re.I))
        if not skip:
            break
        rest = rest[skip.end():]
    word = re.match(r"[A-Za-z]+", rest)
    return word.group(0).upper() if word else ""


def fill(text, params, name):
    def replace(match):
        key = match.group(1) or match.group(2) or match.group(3)
        if key not in params:
            raise ValueError("%s has the parameter %s, and the record gives no value for it" % (name, key))
        return params[key]
    return PARAMETER.sub(replace, text)


def query_text(name, params=None, values=None):
    text = read_text(os.path.join(QUERIES, name))
    if values:
        if not VALUES_BLOCK.search(text):
            raise ValueError("%s has no VALUES block, and the record gives values for it" % name)
        text = VALUES_BLOCK.sub(lambda m: "%s %s %s" % (m.group(1), values, m.group(2)), text, count=1)
    return fill(text, params or {}, name)


def run(store, name, entry):
    """Counts of one query: {"rows": n} for a read, {"added": n, "removed": n} for an update."""
    for earlier in entry.get("after", []):
        store.update(query_text(earlier))
    text = query_text(name, entry.get("params"), entry.get("values"))
    if first_keyword(text) in UPDATE_KEYWORDS:
        before = set(store)
        store.update(text)
        after = set(store)
        return {"added": len(after - before), "removed": len(before - after)}
    result = store.query(text)
    if isinstance(result, ox.QueryBoolean):
        return {"rows": 1 if bool(result) else 0}
    return {"rows": sum(1 for _ in result)}


COUNT_KEYS = ("rows", "added", "removed")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--update", action="store_true", help="write the counts of this run to the record")
    ap.add_argument("-v", "--verbose", action="store_true", help="show each query")
    args = ap.parse_args()

    record = json.loads(read_text(RECORD)) if os.path.exists(RECORD) else {}
    names = sorted(n for n in os.listdir(QUERIES) if n.endswith(QUERY_EXTENSIONS))
    dump = load_store().dump(format=ox.RdfFormat.N_QUADS)

    problems = []
    for name in names:
        entry = record.get(name, {})
        try:
            counts = run(copy_of(dump), name, entry)
        except Exception as error:  # a syntax error, a missing parameter, a missing file
            problems.append("%s: %s" % (name, str(error).split("\n")[0]))
            continue
        expected = {k: entry[k] for k in COUNT_KEYS if k in entry}
        if args.verbose:
            print("%-44s %s" % (name, counts))
        if args.update:
            record[name] = {k: v for k, v in entry.items() if k not in COUNT_KEYS}
            record[name].update(counts)
        elif name not in record:
            problems.append("%s: the record has no entry. The run gives %s" % (name, counts))
        elif counts != expected:
            problems.append("%s: the record says %s, and the run gives %s" % (name, expected, counts))
    for name in sorted(set(record) - set(names)):
        if args.update:
            del record[name]
        else:
            problems.append("%s: the record has an entry, and the file does not exist" % name)

    for problem in problems:
        print(problem)
    if args.update and not problems:
        with io.open(RECORD, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        print("Wrote the counts of %d queries to %s." % (len(names), os.path.relpath(RECORD, REPO)))
    elif not problems:
        print("%d queries give the recorded counts." % len(names))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
