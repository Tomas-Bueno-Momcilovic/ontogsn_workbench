"""Check that each recorded excerpt of a policy still stands, word for word,
in the policy file.

The organization and audit ontology records each passage a control rests
on as an nf:Excerpt of an nf:File: its text (nf:hasText) and the
SHA-256 of that text (nf:hasTextChecksum). The file itself is under the
example's root, at its nf:hasPath. An excerpt holds when its text still
has the recorded checksum, and the file, read with LF line endings, still
contains the text word for word. So a later change of the file that touches
an excerpt is found, and so is a change of the recorded text.

The hub runs this program when it fetches the evidence set policy-excerpts
(`python tools/builder/example.py connect policy-excerpts --fetch`, or "Re-run the
checks"). It prints SPARQL JSON results, one row per excerpt, as a check
query would: the excerpt, its label, the file, the outcome and the reason.

    python policy-excerpts.unchanged.py --root <example root> --endpoint kg/nf [--file File_678c4cbe]
"""
import argparse
import glob
import hashlib
import json
import os
import sys

import rdflib

NF = rdflib.Namespace('https://w3id.org/OntoGSN/example/n-financials/nf#')
XSD_BOOLEAN = 'http://www.w3.org/2001/XMLSchema#boolean'


def load(folder):
    """The ontology: every Turtle file of the endpoint's folder."""
    g = rdflib.Graph()
    files = sorted(glob.glob(os.path.join(folder, '*.ttl')))
    if not files:
        sys.exit('no Turtle file in %s' % folder)
    for f in files:
        g.parse(f, format='turtle')
    return g


def check(g, root, only=None):
    """One row per excerpt: (excerpt, label, file label, outcome, reason)."""
    rows = []
    for ex in sorted(set(g.subjects(rdflib.RDF.type, NF.Excerpt)), key=str):
        file_ = g.value(ex, NF.excerptOf)
        if only and (file_ is None or str(file_).rsplit('#', 1)[-1] != only):
            continue
        text = str(g.value(ex, NF.hasText) or '')
        recorded = str(g.value(ex, NF.hasTextChecksum) or '')
        label = str(g.value(ex, rdflib.RDFS.label) or ex)
        file_label = str(g.value(file_, rdflib.RDFS.label) or file_) if file_ is not None else '?'
        path = str(g.value(file_, NF.hasPath) or '') if file_ is not None else ''
        if not text:
            rows.append((ex, label, file_label, False, 'the excerpt records no text'))
            continue
        if hashlib.sha256(text.encode('utf-8')).hexdigest() != recorded:
            rows.append((ex, label, file_label, False,
                         'the recorded text no longer has its recorded checksum'))
            continue
        try:
            with open(os.path.join(root, path), 'rb') as fh:
                content = fh.read().replace(b'\r\n', b'\n').decode('utf-8')
        except (OSError, UnicodeDecodeError) as exc:
            rows.append((ex, label, file_label, False, 'the file cannot be read (%s)' % exc))
            continue
        if text in content:
            rows.append((ex, label, file_label, True, 'found word for word'))
        else:
            rows.append((ex, label, file_label, False, 'the file no longer contains the text'))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--root', required=True, help='the example root, which the file paths are under')
    ap.add_argument('--endpoint', required=True, help='the ontology folder, relative to the root')
    ap.add_argument('--file', help='only the excerpts of this nf:File (its local name)')
    a = ap.parse_args(argv)
    g = load(os.path.join(a.root, a.endpoint))
    bindings = []
    for ex, label, file_label, ok, reason in check(g, a.root, a.file):
        bindings.append({
            'Excerpt': {'type': 'uri', 'value': str(ex)},
            'label': {'type': 'literal', 'value': label},
            'file': {'type': 'literal', 'value': file_label},
            'outcome': {'type': 'literal', 'datatype': XSD_BOOLEAN, 'value': 'true' if ok else 'false'},
            'reason': {'type': 'literal', 'value': reason},
        })
    json.dump({'head': {'vars': ['Excerpt', 'label', 'file', 'outcome', 'reason']},
               'results': {'bindings': bindings}}, sys.stdout, ensure_ascii=True, indent=1)
    sys.stdout.write('\n')


if __name__ == '__main__':
    main()
