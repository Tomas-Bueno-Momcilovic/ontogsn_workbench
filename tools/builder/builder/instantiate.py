"""Instantiating a template argument from knowledge-graph data.

A GSN template is an argument written once, with placeholders -- `<cycle>`,
`<software>`, `<control>` -- and multiplicities on its relationships ("1..N
years"). OntoGSN marks its elements `gsn:uninstantiated` and points at the
data with an InstantiationDataReference. Instantiating the template means
replacing every placeholder with a value from the data, once per distinct
value, and hanging the result where the template said it goes.

The truth files, in assurance/instantiation/, beside argument/:

    instantiation/<name>.json        the spec: the element the instances hang
                                     from, the knowledge-graph class each
                                     placeholder draws its values from, and
                                     the branch constraints the template
                                     cannot state itself
    instantiation/RQ-RSC-<name>_rows.rq  the SPARQL query that produces the
                                     rows from the knowledge graph
    instantiation/<name>.rows.json   the rows: one per combination of values,
                                     as the query returned them (SPARQL JSON
                                     results) or as a plain list of objects

The template is the case's own (its `gsn:uninstantiated` elements), or a
pattern file outside the case that the spec names (`"pattern":
"process/audit-pattern.ttl"`). A pattern's top claims hang from the anchor
of the case, every pattern element is copied, and an instance names the
pattern element it instantiates by the pattern's IRI and id. The spec also
names the argument the instances form and its module (`"argument"`), the
pattern elements it leaves alone and why (`"leave"`), the tags an element's
instances carry (`"tags"`, gsnaug:tag), and an artefact per value of a
variable that the pattern does not draw (`"artefacts"`: the control file
behind each solution, with its name, location, creator, date and storage).
`"statements"` gives the instances of an element other words than the
pattern's; there a placeholder `<name>_<field>` stands for that column of the
value (`<control_name>`).

A variable may take its words from a map (`"labels"`, inline or a
`*.labels.json` file beside the spec), its id key from a `<name>_key`
column, and ride along extra `<name>_<field>` columns. A variable that
`"collect"`s by another never splits an element: every instance that binds
the other gets one data reference per value among its rows (the two
procedures of one control).

The build reads these with argument/ and expands the template in memory. The
instances are part of the case it writes (assurance/built/assurance-case.ttl,
and one slice per spec in assurance/built/instantiation-<name>.ttl). Nothing is written back
into argument/: the template file stays the author's.

The expansion, from the anchor down:

  * an element's placeholders are its variables. The rows that reach it are
    its parent instance's rows, narrowed by the spec's `where` for it and by
    any fixed placeholder it carries (`<software==general>`);
  * a variable the element introduces -- one not bound above it -- splits
    those rows into one instance per distinct value. An element with no new
    variable is instantiated once, with its parent's binding;
  * a placeholder no variable binds (`<issue_id>`, with no issue data) yields
    nothing, and is said once;
  * an element whose relationship from its parent is `gsn:multiple` or
    `gsn:optional` and that introduces no variable exists only for what it
    holds: with nothing instantiated under it, it is dropped. "0..N issues"
    with no issue data is zero issues, not one empty objection per file;
  * the instantiation data references attached to an element are
    instantiated with that element's binding. A context or an artefact is
    bound only by the placeholders in its own words, so the owners whose
    words agree share one context, and the claims that cite one file share
    one artefact. Its challengers are instantiated as roots with its binding,
    and hung off the instance;
  * an element inside the template that is not `gsn:uninstantiated` is
    concrete already and is linked, not copied.

Ids are the template id with each placeholder replaced by its value's key:
`<a>.<cy>.G1.1.<s>.<ct>` makes `RSC.2025.G1.1.Gatekeep.IAM01`. A template id
with no placeholder gets the keys after it, in the order their variables
were bound: `Ev` makes `Ev.25f90cdc`.
A value is reduced to [A-Za-z0-9_] for the id. Two values that reduce to one
key refuse the instantiation rather than share an element.

Data references. One gsn:InstantiationDataReference per distinct (placeholder,
value), attached to every instance bound to it: `hub:dataItem` names the
knowledge-graph individual (or the literal), `hub:dataClass` its class and,
for a literal, `hub:dataProperty` the property it was read from. The
template's own IDRs are instantiated too, with their labels filled in; like
an artefact, one is bound by the placeholders in its own words, so a
reference whose words name no placeholder is one shared instance. Every
instance says `hub:instantiates` its template element and
`gsn:instantiationOf` the template argument. The instances of one template
argument are collected in an argument of their own, `<id>-instantiated`,
inside the same module.

The template's references to its data. The template declares, per element it
instantiates, a gsn:InstantiationDataReference that `gsn:refersTo` an
artefact: the knowledge-graph selection the element's instances are made
from. The spec's "references" map that artefact to the SPARQL query that
selects it:

    "references": {
      "RSC:Ev.cycles": {"query": "RQ-RSC-rsc_years.rq", "about": "..."}
    }

A template without such references (a pattern) names the element whose
instances the selection hangs on instead, and the build makes the artefact
(`<prefix>:Ev.<name>`) and the data reference (`<prefix>:IDR.<name>`):

    "references": {
      "cycles": {"element": "<a>.S1", "query": "RQ-RSC-rsc_years.rq", "about": "..."}
    }

`hub.py instantiate --fetch` runs each query and keeps its result beside
the rows (instantiation/<name>.<selection>.rows.json, with the time it ran). The
build gives the artefact the result as its `hub:snippet` and the query as the
mechanism it is generable with and was generated with (OntoGSN Augmentation,
`gsnaug:generableWith` / `gsnaug:generatedWith`, one `M-<spec>-<name>`
per reference), so the viewer shows the table on the artefact and the audit
counts the query among the automated mechanisms. A reference whose artefact
the case does not declare refuses the build; one not fetched yet is said.
"""

from __future__ import annotations

import datetime
import json
import os
import re
from typing import NamedTuple

from ac import config
from builder.source import Declared, local_name, natural_key

#: `<name>` or `<name==fixed>`. The name is a variable; a fixed value is a
#: constraint on the branch and the text that replaces the placeholder.
PLACEHOLDER = re.compile(r'<([A-Za-z_][A-Za-z0-9_]*)(?:==([^<>]*))?>')
#: A placeholder in a template element's id: `<a>.<cy>.G1.1.<s>.<ct>`. The
#: spec's "ids" says which variable each stands for; the instance's id has
#: the value's key in its place (`RSC.2025.G1.1.Gatekeep.IAM01`).
ID_PLACEHOLDER = re.compile(r'<([A-Za-z_][A-Za-z0-9_]*)>')
_KEY_CLEAN = re.compile(r'[^A-Za-z0-9_]+')

#: Prefixes every spec may use without declaring them.
BASE_PREFIXES = {
    'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
    'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
    'xsd': 'http://www.w3.org/2001/XMLSchema#',
    'owl': 'http://www.w3.org/2002/07/owl#',
    'schema': 'http://schema.org/',
    'gsn': config.GSN,
}

#: The OntoGSN Augmentation, for the reference artefacts' mechanisms.
GSNAUG = 'https://w3id.org/OntoGSN/augmentation#'
PROV = 'http://www.w3.org/ns/prov#'

TTL_CLASS = {
    'goal': 'Goal', 'strategy': 'Strategy', 'solution': 'Solution',
    'context': 'Context', 'assumption': 'Assumption',
    'justification': 'Justification', 'defeater': 'Defeater',
}

ROWS_SUFFIX = '.rows.json'


def query_id(spec, part):
    """The ID of a query of a spec: RQ-RSC-<spec>_<part>, with each dot or hyphen of the
    spec name as an underscore (the section "Query IDs" of CLAUDE.md)."""
    return 'RQ-RSC-%s_%s' % (re.sub(r'[.-]', '_', spec), part)


def data_stem(spec, query_path):
    """The stem of the data files of a selection: <spec>.<selection>. A query named
    RQ-RSC-<spec>_<selection>.rq gives it, so the data files keep the name of the spec
    when the query has an ID. Any other query gives its own stem."""
    stem = os.path.splitext(os.path.basename(query_path))[0]
    prefix = query_id(spec, '')
    return '%s.%s' % (spec, stem[len(prefix):]) if stem.startswith(prefix) and len(stem) > len(prefix) else stem
#: A file of words for a variable's values (a spec's "labels"), not a spec.
LABELS_SUFFIX = '.labels.json'


class InstantiationError(Exception):
    """A spec, a rows file or an expansion that cannot be honoured. Fatal to
    the build: nothing is written, the previous case stands."""


class Reference(NamedTuple):
    """One "references" entry of a spec: the query whose result is the
    artefact a template's data reference points at."""

    artefact: str       # the artefact id: declared by the case, or made here
    name: str           # the short name: RQ-RSC-rsc_years.rq -> years, or the key (cycles)
    query_path: str
    rows_path: str      # the result, SPARQL JSON plus "ran" and "endpoint"
    about: str
    label: str          # the artefact's words, and the mechanism's unless query_label says
    element: str | None = None  # the template element whose instances it hangs on
    query_label: str = ''       # what the query does: the mechanism's words


class Value(NamedTuple):
    """One bound value of one variable."""

    key: str            # the id-safe form, [A-Za-z0-9_]
    display: str        # what replaces the placeholder in the words
    iri: str | None     # the knowledge-graph individual, when the value is one
    literal: str | None  # the literal, when the value is one
    is_default: bool    # the spec's stand-in for a missing value (no data item)
    path: str | None = None  # where the item is kept, from a `<name>_path` column
    label: str | None = None  # the item's own label, from a `<name>_label` column
    extra: dict | None = None  # the other `<name>_<field>` columns: field -> (kind, text)


def clean_key(text):
    key = _KEY_CLEAN.sub('_', str(text)).strip('_')
    return key or '_'


def placeholders(text):
    """[(name, fixed or None)] in order of appearance, each name once."""
    seen, out = set(), []
    for m in PLACEHOLDER.finditer(text or ''):
        if m.group(1) not in seen:
            seen.add(m.group(1))
            out.append((m.group(1), m.group(2)))
    return out


# ------------------------------------------------------------------- the spec

class Spec:
    """One instantiation/<name>.json, read and checked."""

    def __init__(self, path, data):
        if not isinstance(data, dict):
            raise InstantiationError('%s: a spec is a JSON object' % os.path.basename(path))
        self.path = os.path.abspath(path)
        self.dir = os.path.dirname(self.path)
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.about = str(data.get('template') or data.get('about') or '').strip()
        self.anchor = str(data.get('anchor') or '').strip()
        if not self.anchor:
            raise InstantiationError('%s: the spec names no "anchor" -- the element '
                                     'the instances hang from' % self.name)
        self.prefix = str(data.get('prefix') or
                          (self.anchor.split(':', 1)[0] if ':' in self.anchor
                           else self.name.upper()))
        self.prefixes = dict(BASE_PREFIXES)
        for k, v in (data.get('prefixes') or {}).items():
            self.prefixes[str(k)] = str(v)
        # The template: a pattern file of its own (an OntoGSN template
        # argument outside the case), or the case's own template elements.
        # A pattern path is relative to the hub root, beside assurance/.
        pattern = str(data.get('pattern') or '').strip()
        self.pattern_path = None
        if pattern:
            hub_root = os.path.dirname(os.path.dirname(self.dir))
            candidates = [pattern] if os.path.isabs(pattern) else \
                [os.path.join(hub_root, pattern), os.path.join(self.dir, pattern)]
            for cand in candidates:
                if os.path.exists(cand):
                    self.pattern_path = os.path.abspath(cand)
                    break
            if not self.pattern_path:
                raise InstantiationError('%s: the pattern %r is not a file (looked in %s)'
                                         % (self.name, pattern, ', '.join(candidates)))
        # The argument the instances form, and the module that holds it. By
        # default `<template argument>-instantiated`, in the template's module.
        arg = data.get('argument') or {}
        self.argument_id = str(arg.get('id') or '').strip() or None
        self.argument_label = str(arg.get('label') or '').strip() or None
        self.argument_module = str(arg.get('module') or '').strip() or None
        variables = data.get('variables') or {}
        if not isinstance(variables, dict) or not variables:
            raise InstantiationError('%s: the spec declares no "variables" -- the '
                                     'placeholders and the classes they draw from'
                                     % self.name)
        self.variables = {}
        for name, v in variables.items():
            if not re.match(r'^[A-Za-z_][A-Za-z0-9_]*$', str(name)):
                raise InstantiationError('%s: %r is not a placeholder name' % (self.name, name))
            v = dict(v or {})
            if v.get('with') is not None and str(v['with']) not in variables:
                raise InstantiationError('%s: %s rides "with" %r, which is not a variable'
                                         % (self.name, name, v['with']))
            # A collected variable never splits an element: every instance
            # that binds the variable it is collected by gets one data
            # reference per value among its rows (the procedures of a control).
            if v.get('collect') is not None and str(v['collect']) not in variables:
                raise InstantiationError('%s: %s is collected by %r, which is not a variable'
                                         % (self.name, name, v['collect']))
            if v.get('collect') is not None and v.get('with') is not None:
                raise InstantiationError('%s: %s cannot both ride "with" and be "collect"ed'
                                         % (self.name, name))
            # The words a value takes instead of its label: a map from the
            # value's local name (or key) to the words, or the name of a JSON
            # file beside the spec that holds that map under "labels". An
            # entry is the words, or an object with them as "statement".
            v['labels_map'] = self._labels(name, v.get('labels'))
            v['class_iri'] = self.expand(v.get('class')) if v.get('class') else None
            v['property_iri'] = self.expand(v.get('property')) if v.get('property') else None
            v['datatype_iri'] = self.expand(v.get('datatype')) if v.get('datatype') else None
            ns = v.get('namespace')
            if not ns and v['class_iri']:
                ns = _namespace_of(v['class_iri'])
            v['namespace_iri'] = self.expand(ns) if ns else None
            self.variables[str(name)] = v
        self.where = {}
        for eid, conds in (data.get('where') or {}).items():
            if not isinstance(conds, dict):
                raise InstantiationError('%s: "where" for %s must map variables to '
                                         'values' % (self.name, eid))
            for var in conds:
                if var not in self.variables:
                    raise InstantiationError('%s: "where" for %s names %r, which is '
                                             'not a variable' % (self.name, eid, var))
            self.where[str(eid)] = conds
        self.constants = {str(k): str(v) for k, v in (data.get('constants') or {}).items()}
        # The template elements this spec does not instantiate, each with
        # why: {"<a>.<cy>.G1.1.<s>.<ct>_<i>": "the issues come from a connection"}. What
        # hangs below one is left too.
        self.leave = {str(k): str(v) for k, v in (data.get('leave') or {}).items()}
        # The placeholders of the template's ids, and the variable each
        # stands for: {"a": "audit", "cy": "cycle", ...}.
        self.ids = {str(k): str(v) for k, v in (data.get('ids') or {}).items()}
        for k, v in self.ids.items():
            if v not in self.variables:
                raise InstantiationError('%s: "ids" maps <%s> to %r, which is not a variable'
                                         % (self.name, k, v))
        # The challengers the rows decide: a template element that challenges
        # one of several targets (a gsn:choice between the claim, its
        # solution and the link between them, say). "by" names the variables
        # whose values make its instances even where its words do not
        # mention them (one issue goal per issue). "target" names the field
        # of the first of them, a `<by>_<target>` column, that holds the
        # template id of the target the row chooses: the instance is made
        # against that target only. "statements" gives the words per target,
        # where the template's words name the alternatives together.
        self.challengers = {}
        for tid, c in (data.get('challengers') or {}).items():
            c = dict(c or {})
            by = c.get('by') or []
            by = [by] if isinstance(by, str) else [str(x) for x in by]
            for var in by:
                if var not in self.variables:
                    raise InstantiationError('%s: the challenger %s is made "by" %r, which is '
                                             'not a variable' % (self.name, tid, var))
            target = str(c.get('target') or '').strip()
            if target and not by:
                raise InstantiationError('%s: the challenger %s chooses its target by a field '
                                         'of a "by" variable, and names none' % (self.name, tid))
            self.challengers[str(tid)] = {
                'by': by, 'target': target,
                'statements': {str(k): str(v) for k, v in (c.get('statements') or {}).items()},
            }
        # The words an element's instances take in place of the template's
        # statement: {"<a>.<cy>.G1.1.<s>.<ct>": "<software> adequately
        # implements <control> (<control_name>)."}. A placeholder
        # `<name>_<field>` stands for that column of the value (`field`).
        self.statements = {str(k): str(v) for k, v in (data.get('statements') or {}).items()}
        # The tags an element's instances carry (gsnaug:tag), with the
        # placeholders filled in: {"<a>.<cy>.G1.1.<s>.<ct>": ["<area>"]}.
        self.tags = {}
        for tid, texts in (data.get('tags') or {}).items():
            texts = [texts] if isinstance(texts, str) else list(texts or [])
            self.tags[str(tid)] = [str(t) for t in texts]
        # An artefact the template does not draw: one per value of a
        # variable, referred to by the instances of an element that bind it
        # (the control file behind a solution). It carries the item's label
        # as its own, where it is kept, who made it and when.
        self.artefacts = {}
        for tid, a in (data.get('artefacts') or {}).items():
            a = dict(a or {})
            if not str(a.get('id') or '').strip():
                raise InstantiationError('%s: the artefact of %s names no "id"' % (self.name, tid))
            if a.get('by') not in self.variables:
                raise InstantiationError('%s: the artefact of %s is "by" %r, which is not a '
                                         'variable' % (self.name, tid, a.get('by')))
            st = a.get('storage') or None
            if st is not None and not str(st.get('id') or '').strip():
                raise InstantiationError('%s: the storage of the artefact of %s names no "id"'
                                         % (self.name, tid))
            self.artefacts[str(tid)] = {
                'id': str(a['id']).strip(), 'by': a['by'], 'about': str(a.get('about') or ''),
                'storage': ({'id': str(st['id']).strip(), 'label': str(st.get('label') or st['id']),
                             'url': str(st.get('url') or '')} if st else None),
            }
        # The knowledge-graph links between the variables' items, for the
        # Links tab: {"from": var, "property": CURIE, "to": var}. Documentation
        # of the join the rows query makes; nothing here is derived from them.
        self.links = []
        for link in data.get('links') or []:
            link = dict(link or {})
            for end in ('from', 'to'):
                if link.get(end) not in self.variables:
                    raise InstantiationError('%s: a link names %r, which is not a variable'
                                             % (self.name, link.get(end)))
            link['property_iri'] = self.expand(link.get('property') or 'gsnaug:linksTo') \
                if link.get('property') else None
            self.links.append(link)
        self.query_path = os.path.join(self.dir, str(data.get('query') or query_id(self.name, 'rows') + '.rq'))
        self.rows_path = os.path.join(self.dir, str(data.get('rows') or self.name + ROWS_SUFFIX))
        self.endpoint = str(data.get('endpoint') or '').strip() or None
        # The template's references to its data: artefact id -> the query
        # that selects it. The results file sits beside the query.
        # Two forms. Keyed by an artefact the case declares, with a data
        # reference of the template that refers to it. Or keyed by a short
        # name, with the template "element" whose instances the selection
        # hangs on: the build then makes the artefact (`<prefix>:Ev.<name>`)
        # and the data reference (`<prefix>:IDR.<name>`) itself, for a
        # template that declares neither, such as a pattern.
        self.references = []
        seen = set()
        for key, r in (data.get('references') or {}).items():
            if not isinstance(r, dict) or not str(r.get('query') or '').strip():
                raise InstantiationError('%s: the reference for %s names no "query"'
                                         % (self.name, key))
            qpath = os.path.join(self.dir, str(r['query']).strip())
            stem = data_stem(self.name, qpath)
            element = str(r.get('element') or '').strip() or None
            if element:
                short = str(key).strip()
                artefact = '%s:Ev.%s' % (self.prefix, short)
            else:
                short = stem[len(self.name) + 1:] if stem.startswith(self.name + '.') else stem
                artefact = str(key).strip()
            if not re.match(r'^[A-Za-z0-9_-]+$', short) or short in seen:
                raise InstantiationError('%s: the reference %r needs a name of its own '
                                         '([A-Za-z0-9_-], unique in the spec)'
                                         % (self.name, key if element else r['query']))
            seen.add(short)
            rows = os.path.join(self.dir, str(r.get('rows') or (stem + ROWS_SUFFIX)))
            self.references.append(Reference(
                artefact, short, qpath, rows,
                str(r.get('about') or '').strip(),
                str(r.get('label') or '').strip() or ('the %s selection (%s)' % (short, os.path.basename(qpath))),
                element, str(r.get('query_label') or '').strip()))

    def _labels(self, var, labels):
        """The words a variable's values take, as {local name or key: words}."""
        if not labels:
            return {}
        source = labels
        if isinstance(labels, str):
            path = os.path.join(self.dir, labels)
            try:
                with open(path, encoding='utf-8') as fh:
                    source = json.load(fh)
            except (OSError, ValueError) as exc:
                raise InstantiationError('%s: the labels of %s (%s) are not readable as JSON (%s)'
                                         % (self.name, var, labels, exc))
            if isinstance(source, dict) and isinstance(source.get('labels'), dict):
                source = source['labels']
        if not isinstance(source, dict):
            raise InstantiationError('%s: the labels of %s map values to words' % (self.name, var))
        out = {}
        for k, v in source.items():
            words = v.get('statement') or v.get('label') if isinstance(v, dict) else v
            if words:
                out[str(k)] = str(words).strip()
        return out

    def field(self, name):
        """(variable, field) when a placeholder names a `<name>_<field>`
        column of a variable (`control_name`), else None."""
        if name in self.variables:
            return None
        for var in self.variables:
            if name.startswith(var + '_') and name[len(var) + 1:] not in _OWN_FIELDS:
                return var, name[len(var) + 1:]
        return None

    def expand(self, term):
        """A CURIE in the spec's prefixes, or an IRI, to a full IRI string."""
        term = str(term).strip()
        if term.startswith('<') and term.endswith('>'):
            term = term[1:-1]
        if '://' in term or term.startswith('urn:'):
            return term
        if ':' in term:
            prefix, rest = term.split(':', 1)
            if prefix in self.prefixes:
                return self.prefixes[prefix] + rest
        raise InstantiationError('%s: %r is neither an IRI nor a CURIE in a declared '
                                 'prefix (%s)' % (self.name, term,
                                                  ', '.join(sorted(self.prefixes))))

    def rel(self, path):
        """A path relative to the hub root, with forward slashes."""
        root = os.path.dirname(self.dir)
        try:
            return os.path.relpath(path, root).replace('\\', '/')
        except ValueError:
            return path


def _namespace_of(iri):
    for sep in ('#', '/'):
        if sep in iri:
            return iri.rsplit(sep, 1)[0] + sep
    return iri


def load_specs(instantiation_dir):
    """Every `*.json` under the directory that is not a rows file, as Specs."""
    if not instantiation_dir or not os.path.isdir(instantiation_dir):
        return []
    specs = []
    for name in sorted(os.listdir(instantiation_dir)):
        if not name.endswith('.json') or name.endswith(ROWS_SUFFIX)                 or name.endswith(LABELS_SUFFIX):
            continue
        path = os.path.join(instantiation_dir, name)
        try:
            with open(path, encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            raise InstantiationError('%s: not readable as JSON (%s)' % (name, exc))
        specs.append(Spec(path, data))
    return specs


# ------------------------------------------------------------------- the rows

def load_rows(spec):
    """The rows file as a list of {variable: Value or None}. A missing file is
    an empty list -- a spec waiting for its data instantiates nothing."""
    if not os.path.exists(spec.rows_path):
        return []
    try:
        with open(spec.rows_path, encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise InstantiationError('%s: not readable as JSON (%s)'
                                 % (os.path.basename(spec.rows_path), exc))
    return normalize_rows(spec, data)


def normalize_rows(spec, data):
    if isinstance(data, dict) and isinstance(data.get('results'), dict):
        raw = data['results'].get('bindings') or []
    elif isinstance(data, list):
        raw = data
    else:
        raise InstantiationError('%s: rows are a JSON list of objects or a SPARQL '
                                 'JSON results document' % os.path.basename(spec.rows_path))
    rows = []
    for i, row in enumerate(raw):
        if not isinstance(row, dict):
            raise InstantiationError('%s: row %d is not an object'
                                     % (os.path.basename(spec.rows_path), i + 1))
        rows.append({var: _value(spec, var, row.get(var), row.get(var + '_label'),
                                 row.get(var + '_path'), row.get(var + '_key'),
                                 _extra(spec, var, row))
                     for var in spec.variables})
    return rows


#: The `<name>_<field>` columns the reader takes itself.
_OWN_FIELDS = ('label', 'path', 'key')


def _extra(spec, var, row):
    """The other `<name>_<field>` columns of a row: what rides along with
    the item (who made a file, and when). A column that is another
    variable's is not one."""
    out = {}
    for col, cell in row.items():
        if not col.startswith(var + '_') or col in spec.variables:
            continue
        field = col[len(var) + 1:]
        if field and field not in _OWN_FIELDS:
            out[field] = _cell(cell)
    return out or None


def _cell(raw):
    """(kind, text) from a SPARQL JSON cell or a plain string."""
    if isinstance(raw, dict):
        kind = raw.get('type', 'literal')
        return ('uri' if kind == 'uri' else 'literal'), str(raw.get('value', ''))
    return None, str(raw)


def load_references(spec):
    """The fetched results of the spec's references, by artefact id:
    {'cols': [...], 'rows': [{col: (kind, text)}], 'ran': ..., 'endpoint': ...}.
    A reference not fetched yet is absent."""
    out = {}
    for ref in spec.references:
        if not os.path.exists(ref.rows_path):
            continue
        try:
            with open(ref.rows_path, encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            raise InstantiationError('%s: not readable as JSON (%s)'
                                     % (os.path.basename(ref.rows_path), exc))
        if not isinstance(data, dict) or not isinstance(data.get('results'), dict):
            raise InstantiationError('%s: a reference result is a SPARQL JSON results '
                                     'document' % os.path.basename(ref.rows_path))
        raw = data['results'].get('bindings') or []
        cols = list((data.get('head') or {}).get('vars') or [])
        rows = []
        for row in raw:
            if not isinstance(row, dict):
                raise InstantiationError('%s: a row is not an object'
                                         % os.path.basename(ref.rows_path))
            rows.append({c: _cell(row[c]) for c in row})
            for c in row:
                if c not in cols:
                    cols.append(c)
        out[ref.artefact] = {'cols': cols, 'rows': rows,
                             'ran': str(data.get('ran') or ''),
                             'endpoint': str(data.get('endpoint') or '')}
    return out


def _short_cell(cell, width=42):
    """A cell as the snippet shows it: an IRI by its local name, a literal
    as it is, clipped to `width` (None: whole)."""
    if cell is None:
        return ''
    kind, text = cell
    if kind == 'uri':
        text = local_name(text)
    text = ' '.join(str(text).split())
    return text if width is None or len(text) <= width else text[:width - 1] + '…'


def table_json(cols, data, more=0):
    """A tabular result as the viewer draws it (`hub:snippetTable`, beside
    the text grid in `hub:snippet`): the columns, the rows as lists of cell
    texts, unclipped, and how many rows were left out. The viewer decides
    from the values which columns wrap."""
    return json.dumps({'columns': [str(c) for c in cols], 'rows': data, 'more': int(more)},
                      ensure_ascii=False)


def _table_json(cols, rows, limit=60):
    """The rows of `_table` as `table_json`, or '' when there are none."""
    if not rows:
        return ''
    data = [[_short_cell(r.get(c), width=None) for c in cols] for r in rows[:limit]]
    return table_json(cols, data, max(0, len(rows) - limit))


def _table(cols, rows, limit=60):
    """The rows as the text table an artefact carries in `hub:snippet`."""
    if not rows:
        return '(no rows)'
    data = [[_short_cell(r.get(c)) for c in cols] for r in rows[:limit]]
    widths = [max([len(c)] + [len(d[i]) for d in data]) for i, c in enumerate(cols)]
    lines = [' | '.join(c.ljust(widths[i]) for i, c in enumerate(cols)),
             '-+-'.join('-' * w for w in widths)]
    lines += [' | '.join(d[i].ljust(widths[i]) for i in range(len(cols))) for d in data]
    text = '\n'.join(ln.rstrip() for ln in lines)
    if len(rows) > limit:
        text += '\n… %d more row(s)' % (len(rows) - limit)
    return text


def _value(spec, var, raw, label=None, path=None, key=None, extra=None):
    v = spec.variables[var]
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        default = v.get('default')
        if default is None:
            return None
        return Value(clean_key(default), (v.get('labels_map') or {}).get(str(default), str(default)),
                     None, None, True)
    kind, text = _cell(raw)
    text = text.strip()
    iri = literal = None
    if v.get('datatype_iri') and kind != 'uri':
        literal = text
    elif kind == 'uri' or '://' in text or text.startswith('urn:'):
        iri = text
    elif ':' in text and text.split(':', 1)[0] in spec.prefixes:
        iri = spec.expand(text)
    elif v.get('namespace_iri'):
        iri = v['namespace_iri'] + text
    else:
        literal = text
    if label is not None:
        _k, display = _cell(label)
        display = display.strip() or None
    else:
        display = None
    # A local name may be percent-encoded ("Some%20Tool%20%28ST%29"): the words
    # and the id key come from the decoded form.
    name = _decoded(local_name(iri)) if iri else literal
    own = display
    if display is None:
        display = name
    # The id key: the `<name>_key` column, else the name reduced.
    id_key = clean_key(_cell(key)[1].strip()) if key is not None and _cell(key)[1].strip() else clean_key(name)
    # The spec's words for the value, by its local name, its key or its name.
    words = v.get('labels_map') or {}
    for k in (local_name(iri) if iri else None, name, clean_key(name), id_key):
        if k and k in words:
            display = words[k]
            break
    where = _cell(path)[1].strip() if path is not None else ''
    return Value(id_key, display, iri, literal, False, where or None, own, extra)


def _decoded(text):
    from urllib.parse import unquote
    try:
        return unquote(text)
    except Exception:
        return text


def _matches(val, cond):
    """Does a bound value satisfy a `where` condition? A condition is a value,
    a list of values, or {"not": value}."""
    if isinstance(cond, dict):
        if 'not' in cond:
            return not _matches(val, cond['not'])
        raise InstantiationError('a "where" condition is a value, a list or {"not": value}')
    if isinstance(cond, list):
        return any(_matches(val, c) for c in cond)
    if val is None:
        return False
    cond = str(cond)
    return cond in (val.key, val.display, val.literal or '', local_name(val.iri or '') or '\0') \
        or clean_key(cond) == val.key


# ------------------------------------------------------------ the expansion

class _Template:
    """The declared case indexed the way the expansion walks it."""

    def __init__(self, d: Declared):
        self.d = d
        self.children, self.ctx, self.challengers, self.idrs = {}, {}, {}, {}
        for p, c in d.support:
            self.children.setdefault(p, []).append(c)
        for o, c in d.context:
            self.ctx.setdefault(o, []).append(c)
        for ch, t in d.challenges:
            self.challengers.setdefault(t, []).append(ch)
        # The challengers of a reified link, by the link's key.
        self.link_challengers = {}
        for ch, key in getattr(d, 'link_challenges', []):
            self.link_challengers.setdefault(key, []).append(ch)
        # What something in the template supports: a challenger that is also
        # supported is made where it is supported, not under its target.
        self.supported = {c for _p, c in d.support}
        for idr in d.idrs.values():
            for eid in idr['attached']:
                self.idrs.setdefault(eid, []).append(idr['id'])
        self.artefacts = {k: list(v) for k, v in d.refers.items()}
        for bucket in (self.children, self.ctx, self.challengers, self.idrs,
                       self.link_challengers):
            for k in bucket:
                bucket[k].sort(key=natural_key)
        self.arg_of, self.module_of = {}, {}
        for aid, arg in d.arguments.items():
            for iri in arg['contains']:
                eid = d.id_of.get(iri)
                if eid:
                    self.arg_of[eid] = aid
        for mid, mod in d.modules.items():
            for aid in mod['contains']:
                self.module_of[aid] = mid


class Instantiation:
    """What one spec expands to. Plain dicts and lists; `to_graph` serialises."""

    def __init__(self, spec: Spec, declared: Declared, rows, template: Declared | None = None):
        self.spec, self.d, self.rows = spec, declared, rows
        # The template: the pattern as its own reading, or the case itself.
        # Template elements are looked up in `t`; ids are claimed in `d`.
        self.t = template if template is not None else declared
        self.tpl = _Template(self.t)
        self.elements = {}      # iid -> dict
        self.order = []
        self.bindings = {}      # iid -> {var: Value}
        self.support = []       # (parent id, child iid, relationship type)
        self.context = []       # (owner iid, context iid, type)
        self.challenges = []    # (challenger iid, target iid, type)
        self.refers = []        # (iid, artefact id)
        self.artefacts = {}     # aid -> dict
        self.idrs = {}          # idr id -> dict
        self.references = load_references(spec)   # artefact id -> fetched result
        self.notes = []
        self._said = set()
        self._stack = []
        # Multiplicity findings, aggregated per template edge: five hundred
        # controls without a file yet are one fact, said once with a count.
        self._missing = {}      # (tid, via tid) -> [count, the first wording]
        self._over = {}

    # -- bookkeeping --------------------------------------------------------
    def _say(self, text):
        if text not in self._said:
            self._said.add(text)
            self.notes.append(text)

    def _subst(self, text, b):
        if not text:
            return text

        def rep(m):
            name, fixed = m.group(1), m.group(2)
            if fixed is not None:
                return fixed
            v = b.get(name)
            if v:
                return v.display
            # A field of a bound value: its `<name>_<field>` column.
            var, field = self.spec.field(name) or (None, None)
            _kind, words = ((b[var].extra or {}).get(field) if b.get(var) else None) or (None, '')
            return words.strip() or m.group(0)
        out = PLACEHOLDER.sub(rep, text)
        for k, v in self.spec.constants.items():
            out = out.replace(k, v)
        return out

    def _id_vars(self, tid):
        """The variables a template id names (`<a>.<cy>.G1.1.<s>` names the
        audit, the cycle and the software), in the spec's "ids"."""
        out = []
        for name in ID_PLACEHOLDER.findall(tid or ''):
            var = self.spec.ids.get(name)
            if var is None:
                raise InstantiationError('%s: the id %s has <%s>, which the spec\'s "ids" '
                                         'does not map to a variable' % (self.spec.name, tid, name))
            if var not in out:
                out.append(var)
        return out

    def _id_key(self, var, b):
        """The key a value puts into an id: its own, then those of the
        hidden variables that ride with it and are in the id (the test with
        the evidence: `0cc84623-DnI`)."""
        keys = [b[var].key]
        for w, spec in self.spec.variables.items():
            if spec.get('with') == var and spec.get('in_id', True) and b.get(w) is not None:
                keys.append(b[w].key)
        return '-'.join(keys)

    def _id_for(self, tid, b):
        """The instance id: the template id with each placeholder replaced by
        its value's key. A template id with no placeholder (an artefact the
        spec names, `Ev`) gets the keys after it."""
        if ID_PLACEHOLDER.search(tid or ''):
            def rep(m):
                var = self.spec.ids.get(m.group(1))
                if var is None or b.get(var) is None:
                    raise InstantiationError('%s: the id %s needs <%s>, which this instance '
                                             'does not bind' % (self.spec.name, tid, m.group(1)))
                return self._id_key(var, b)
            return ID_PLACEHOLDER.sub(rep, tid)
        keys = '-'.join(v.key for var, v in b.items()
                        if self.spec.variables[var].get('in_id', True))
        return '%s.%s' % (tid, keys or 'instance')

    def _claim(self, iid, b, what):
        """Refuse an id two different bindings reduce to, or one the case has."""
        if iid in self.d.elements or iid in self.d.artefacts or iid in self.d.idrs:
            raise InstantiationError('%s: the instance id %r is already declared by '
                                     'the case' % (self.spec.name, iid))
        if not config.ID_SHAPE.match(iid):
            raise InstantiationError('%s: %r is not a usable id' % (self.spec.name, iid))
        prior = self.bindings.get(iid)
        if prior is not None and not _same_binding(prior, b):
            raise InstantiationError(
                '%s: two different values reduce to the same id %r (%s vs %s) -- '
                'the %s cannot be told apart' % (
                    self.spec.name, iid, _describe(prior), _describe(b), what))
        self.bindings[iid] = b

    def _narrow(self, rows, tid, names):
        conds = dict(self.spec.where.get(tid, {}))
        for name, fixed in names:
            if fixed is not None:
                conds[name] = fixed
        for var, cond in conds.items():
            rows = [r for r in rows if _matches(r.get(var), cond)]
        return rows

    def _new_vars(self, names, b):
        """The variables an element introduces: the placeholders in its words
        that are not bound above it, plus the hidden variables that ride
        `with` one of them -- a data item that never appears in the words
        (the procedure behind a control) but is bound at the same level and
        gets its own data reference."""
        mentioned = {n for n, fixed in names if fixed is None}
        new = [v for v in self.spec.variables if v in mentioned and v not in b]
        for v, spec in self.spec.variables.items():
            if spec.get('with') in new and v not in b and v not in new:
                new.append(v)
        return new

    def _groups(self, rows, new, b):
        """One group per distinct combination of the new variables' values --
        distinct by the value itself (the IRI or the literal), so two values
        that merely reduce to one id key meet in `_claim` and are refused
        rather than silently merged."""
        if not new:
            return [(dict(b), rows)] if rows else []
        buckets, order = {}, {}
        hidden = {v for v in new if self.spec.variables[v].get('with')}
        for r in rows:
            vals = [r.get(v) for v in new]
            # A row without a value for a variable the words need is not an
            # instance of this element; a hidden variable may be missing.
            if any(val is None and v not in hidden for v, val in zip(new, vals)):
                continue
            # Identity is the item, not its words: one IRI labelled in two
            # languages is one value, and the first label is the one used.
            ident = tuple((val.iri or '', val.literal or '') if val else ('', '')
                          for val in vals)
            if ident not in buckets:
                nb = dict(b)
                for v, val in zip(new, vals):
                    if val is not None:
                        nb[v] = val
                buckets[ident] = (nb, [])
                order[ident] = tuple(natural_key(val.key if val else '') for val in vals)
            buckets[ident][1].append(r)
        return [buckets[k] for k in sorted(buckets, key=lambda t: order[t])]

    def _has_substance(self, iid):
        return any(p == iid for p, _c, _t in self.support) \
            or any(s == iid for s, _a in self.refers)

    def _drop(self, iid):
        """An instance that turned out to hold nothing: take it and what hung
        beside it (contexts, instantiated template IDRs) back out."""
        self.elements.pop(iid, None)
        self.bindings.pop(iid, None)
        self.order = [x for x in self.order if x != iid]
        ctxs = [c for o, c, _t in self.context if o == iid]
        self.context = [e for e in self.context if e[0] != iid]
        for cid in ctxs:
            if not any(c == cid for _o, c, _t in self.context):
                self._drop(cid)
        for key, idr in list(self.idrs.items()):
            if iid in idr['attached']:
                idr['attached'] = [x for x in idr['attached'] if x != iid]
                if not idr['attached']:
                    del self.idrs[key]
        self.refers = [e for e in self.refers if e[0] != iid]

    # -- the walk -----------------------------------------------------------
    def expand(self):
        anchor = self.spec.anchor
        if anchor not in self.d.elements:
            raise InstantiationError('%s: the anchor %r is not an element of the case'
                                     % (self.spec.name, anchor))
        if self.d.elements[anchor]['kind'] in ('module', 'solution', 'context',
                                                'assumption', 'justification'):
            raise InstantiationError('%s: the anchor %s is a %s -- instances hang '
                                     'from a goal or a strategy'
                                     % (self.spec.name, anchor,
                                        self.d.elements[anchor]['kind']))
        if not self.rows:
            self._say('no rows for %s (%s) -- the template is left as it is'
                      % (self.spec.name, self.spec.rel(self.spec.rows_path)))
        # The template's references to its data: each names an artefact the
        # case declares, and a data reference of the template points at it.
        # A reference that names a template element instead is made below,
        # once the instances of that element exist.
        for ref in self.spec.references:
            if ref.element:
                if ref.element not in self.t.elements:
                    raise InstantiationError('%s: the reference %s hangs on %r, which is not '
                                             'an element of the template'
                                             % (self.spec.name, ref.name, ref.element))
                if ref.artefact not in self.references:
                    self._say('%s: the %s selection (%s) has no result yet -- fetch it with '
                              'hub.py instantiate --fetch' % (self.spec.name, ref.name,
                                                             self.spec.rel(ref.query_path)))
                continue
            if ref.artefact not in self.d.artefacts:
                raise InstantiationError(
                    '%s: the reference %s names the artefact %r, which the case does not '
                    'declare -- declare it, and the gsn:InstantiationDataReference that '
                    'refers to it, in the case file' % (self.spec.name, ref.name, ref.artefact))
            if not any(ref.artefact in idr['artefacts'] for idr in self.d.idrs.values()):
                self._say('%s: no data reference of the template refers to %s -- the %s '
                          'selection hangs on nothing' % (self.spec.name, ref.artefact, ref.name))
            if ref.artefact not in self.references:
                self._say('%s: the %s selection (%s) has no result yet -- fetch it with '
                          'hub.py instantiate --fetch' % (self.spec.name, ref.name,
                                                         self.spec.rel(ref.query_path)))
        if self.t is self.d:
            # The case's own template: what the anchor is supported by.
            for kid in self.tpl.children.get(anchor, []):
                if not self.d.elements[kid].get('uninstantiated'):
                    continue                    # concrete already, not template
                self._instantiate(kid, anchor, {}, self.rows,
                                  rel=self.d.relationships.get((anchor, 'supportedBy', kid)),
                                  via=anchor)
        else:
            # A pattern: its roots hang from the anchor of the case.
            for kid in self._pattern_roots():
                self._instantiate(kid, anchor, {}, self.rows, rel=None, via=anchor)
        for ref in self.spec.references:
            if ref.element:
                self._reference(ref)
        self._agreeing_challenges()
        for (tid, via), (n, text) in self._over.items():
            self._say(text if n == 1 else
                      '%s exceeds the template\'s maximum under %d instance(s) of %s'
                      % (tid, n, via))
        for (tid, via), (n, text) in self._missing.items():
            self._say(text if n == 1 else
                      'no data for %s under %d instance(s) of %s -- the template asks '
                      'for at least one, so those claims are undeveloped' % (tid, n, via))
        # An artefact instantiated for an element or a data reference that was
        # dropped afterwards has nothing left referring to it.
        used = {a for _e, a in self.refers}
        used |= {a for idr in self.idrs.values() for a in idr['artefacts']}
        for aid in [a for a in self.artefacts if a not in used]:
            del self.artefacts[aid]
            self.bindings.pop(aid, None)
        return self

    def _agreeing_challenges(self):
        """A template challenger that the template also supports (the
        response goal under "all issues addressed", which challenges the
        issue goal) is made where it is supported. Each of its instances
        then challenges the instances of the target whose values agree with
        its own on every variable both bind: the response to an issue
        challenges that issue's goal, and no other."""
        of = {}
        for iid in self.order:
            el = self.elements.get(iid)
            if el:
                of.setdefault(el['template'], []).append(iid)
        for ch, t in self.t.challenges:
            if ch not in self.tpl.supported:
                continue
            rel = self.t.relationships.get((ch, 'challenges', t)) or {}
            for a in of.get(ch, []):
                ba = self.bindings.get(a) or {}
                for z in of.get(t, []):
                    bz = self.bindings.get(z) or {}
                    shared = set(ba) & set(bz)
                    if shared and all((ba[v].iri, ba[v].literal) == (bz[v].iri, bz[v].literal)
                                      for v in shared) \
                            and not any(c == a and x == z for c, x, _t in self.challenges):
                        self.challenges.append((a, z, rel.get('type')))

    def _chosen(self, row, cfg):
        """The template id of the target a row chooses for a challenger
        (the `<by>_<target>` column), or None."""
        val = row.get(cfg['by'][0]) if cfg['by'] else None
        if val is None or not val.extra:
            return None
        _kind, text = val.extra.get(cfg['target']) or (None, '')
        return text.strip() or None

    def _pattern_roots(self):
        """The goals and strategies of the pattern nothing supports, is
        supported in the context of, or is challenged by: its top claims."""
        below = {c for _p, c in self.t.support} | {c for _o, c in self.t.context}
        below |= {ch for ch, _t in self.t.challenges} | {ch for ch, _k in self.t.link_challenges}
        roots = [eid for eid, el in self.t.elements.items()
                 if el['kind'] in ('goal', 'strategy') and el.get('uninstantiated')
                 and eid not in below]
        if not roots:
            raise InstantiationError('%s: the pattern %s has no top claim to instantiate'
                                     % (self.spec.name, self.spec.rel(self.spec.pattern_path)))
        return sorted(roots, key=natural_key)

    def _reference(self, ref):
        """A selection the spec hangs on the instances of a template element:
        one artefact and one data reference that refers to it, attached to
        every instance of the element."""
        owners = [iid for iid in self.order
                  if self.elements.get(iid, {}).get('template') == ref.element]
        if not owners:
            self._say('%s: no instance of %s -- the %s selection hangs on nothing'
                      % (self.spec.name, ref.element, ref.name))
            return
        key = '%s:IDR.%s' % (self.spec.prefix, ref.name)
        for nid in (key, ref.artefact):
            if nid in self.d.elements or nid in self.d.artefacts or nid in self.d.idrs:
                raise InstantiationError('%s: the id %r of the %s selection is already declared '
                                         'by the case' % (self.spec.name, nid, ref.name))
        self.artefacts[ref.artefact] = {
            'id': ref.artefact, 'template': None, 'label': ref.label, 'desc': ref.about,
            'items': [],
        }
        # The variables the selection lists: those the instances under its
        # owners bind and the owners do not (a hidden variable rides along
        # and is left out), in the spec's order. The map writes them on the
        # data reference instead of its words.
        owned = set(owners)
        found = set()
        for parent, child, _t in self.support:
            if parent in owned:
                found.update(set(self.bindings.get(child) or {})
                             - set(self.bindings.get(parent) or {}))
        selects = [v for v in self.spec.variables
                   if v in found and not self.spec.variables[v].get('with')]
        self.idrs[key] = {
            'id': key, 'template': None, 'placeholder': None, 'value': None,
            'label': ref.label, 'artefacts': [ref.artefact], 'attached': owners,
            'selects': selects,
        }

    def _file_artefact(self, sa, val):
        """The artefact of one value of the variable the spec's artefact is
        "by": one per item, shared by every instance that binds it."""
        iid = self._id_for(sa['id'], {sa['by']: val})
        self._claim(iid, {sa['by']: val}, 'instances of artefact %s' % sa['id'])
        if iid not in self.artefacts:
            self.artefacts[iid] = {
                'id': iid, 'template': None,
                'label': val.label or val.display, 'desc': '',
                'items': [val] if val.iri else [],
                'storage': self._item_storage(val) or sa['storage'],
            }
        return iid

    @staticmethod
    def _item_storage(val):
        """Where one item is kept, when the rows say (`<name>_storage`, with
        `<name>_storage_label`): an audit file exchange for one file, a
        repository for another. None leaves the spec's storage."""
        _k, where = (val.extra or {}).get('storage') or (None, '')
        if not where:
            return None
        _l, label = (val.extra or {}).get('storage_label') or (None, '')
        return {'id': 'Store-' + clean_key(local_name(where) or where),
                'label': label.strip() or _decoded(local_name(where)), 'url': ''}

    def _count(self, bucket, key, text):
        entry = bucket.setdefault(key, [0, text])
        entry[0] += 1

    def _instantiate(self, tid, parent_iid, b, rows, rel=None, target_iid=None, via=None):
        """Instances of template element `tid` under `parent_iid`, or hung off
        `target_iid` as its challengers; `via` is the template element the
        edge comes from. Returns their ids."""
        el = self.t.elements[tid]
        if el['kind'] == 'module':
            raise InstantiationError('%s: %s is a module inside the template'
                                     % (self.spec.name, tid))
        if not el.get('uninstantiated') and self.t is self.d:
            # A concrete element the template shares: link it, do not copy it.
            # A pattern's elements are not in the case, so every one is copied.
            if parent_iid:
                self.support.append((parent_iid, tid, (rel or {}).get('type')))
            if target_iid:
                self.challenges.append((tid, target_iid, (rel or {}).get('type')))
            return [tid]
        if tid in self.spec.leave:
            self._say('%s is left uninstantiated: %s' % (tid, self.spec.leave[tid]))
            return []
        if tid in self._stack:
            raise InstantiationError('%s: the template loops through %s'
                                     % (self.spec.name, ' > '.join(self._stack + [tid])))
        # A challenger the rows decide: made against the target its rows
        # choose, by the spec's variables, with the words for that target.
        cfg = self.spec.challengers.get(tid) if target_iid else None
        if cfg and cfg['statements'].get(via):
            el = dict(el, statement=cfg['statements'][via])
        elif self.spec.statements.get(tid):
            el = dict(el, statement=self.spec.statements[tid])
        text = ' '.join(filter(None, [el['statement'], el['label'], el['desc'], el['comment']]))
        names = [(n, f) for n, f in placeholders(text) if not self.spec.field(n)]
        unknown = [n for n, _f in names if n not in self.spec.variables]
        if unknown:
            self._say('%s mentions <%s>, which no variable binds -- not instantiated'
                      % (tid, '>, <'.join(unknown)))
            return []
        # The variables its id names bind it like the words do: the id says
        # which audit, cycle, software ... an instance belongs to.
        names = names + [(v, None) for v in self._id_vars(tid) if (v, None) not in names]
        rows_t = self._narrow(rows, tid, names)
        if cfg and cfg['target']:
            rows_t = [r for r in rows_t if self._chosen(r, cfg) == via]
        new = self._new_vars(names, b)
        for var in (cfg or {}).get('by', []):
            if var not in b and var not in new:
                new.append(var)
        groups = self._groups(rows_t, new, b)
        rel = rel or {}
        where = ('under %s' % parent_iid) if parent_iid else ('against %s' % target_iid)
        if len(groups) > 1 and not rel.get('multiple') and rel:
            raise InstantiationError(
                '%s: the data gives %s %d instances %s, but the template does not '
                'mark that relationship gsn:multiple -- it does not say how to '
                'repeat it' % (self.spec.name, tid, len(groups), where))
        if rel.get('max') and len(groups) > rel['max']:
            self._count(self._over, (tid, via),
                        '%s has %d instances %s; the template allows at most %d'
                        % (tid, len(groups), where, rel['max']))
        if not groups and (rel.get('min') or 0) >= 1 and not rel.get('optional'):
            self._count(self._missing, (tid, via),
                        'no data for %s %s -- the template asks for at least %d'
                        % (tid, where, rel['min']))
        made = []
        self._stack.append(tid)
        try:
            for nb, grows in groups:
                iid = self._id_for(tid, nb)
                self._claim(iid, nb, 'instances of %s' % tid)
                fresh = iid not in self.elements
                if fresh:
                    self._create(tid, iid, nb, el)
                    for cid in self.tpl.ctx.get(tid, []):
                        self._context(cid, iid, nb, tid, grows)
                    for aid in self.tpl.artefacts.get(tid, []):
                        self.refers.append((iid, self._artefact(aid, nb, tid)))
                    sa = self.spec.artefacts.get(tid)
                    if sa and nb.get(sa['by']) is not None:
                        self.refers.append((iid, self._file_artefact(sa, nb[sa['by']])))
                    for idr in self.tpl.idrs.get(tid, []):
                        self._template_idr(idr, iid, nb)
                    for kid in self.tpl.children.get(tid, []):
                        self._instantiate(kid, iid, nb, grows,
                                          rel=self.t.relationships.get((tid, 'supportedBy', kid)),
                                          via=tid)
                    for ch in self.tpl.challengers.get(tid, []):
                        if ch in self.tpl.supported:
                            continue        # made where it is supported; see _agreeing_challenges
                        self._instantiate(ch, None, nb, grows,
                                          rel=self.t.relationships.get((ch, 'challenges', tid)),
                                          target_iid=iid, via=tid)
                    if not new and (rel.get('multiple') or rel.get('optional')) \
                            and not self._has_substance(iid):
                        self._drop(iid)
                        continue
                    for var, val in nb.items():
                        self._value_idr(var, val, iid)
                    self._collect(iid, nb, grows)
                if parent_iid:
                    self.support.append((parent_iid, iid, rel.get('type')))
                    # The challengers of the template's link from the parent
                    # to this element challenge the instance of that link: the
                    # reified relationship the slice writes for the edge.
                    key = (via, 'supportedBy', tid)
                    if rel.get('type') and fresh:
                        for ch in self.tpl.link_challengers.get(key, []):
                            if ch in self.tpl.supported:
                                continue
                            link_tid = rel.get('id') or 'R-%s-supportedBy-%s' % (via, tid)
                            self._instantiate(
                                ch, None, nb, grows,
                                rel=self.t.relationships.get((ch, 'challenges', link_tid)),
                                target_iid='R-%s-supportedBy-%s' % (parent_iid, iid),
                                via=link_tid)
                if target_iid:
                    self.challenges.append((iid, target_iid, rel.get('type')))
                made.append(iid)
        finally:
            self._stack.pop()
        return made

    def _collect(self, iid, b, rows):
        """The data references of the collected variables: one per value
        among the instance's rows, for an instance that binds the variable
        each is collected by."""
        for var, v in self.spec.variables.items():
            by = v.get('collect')
            if not by or by not in b or var in b:
                continue
            seen = set()
            for r in rows:
                val = r.get(var)
                if val is None or (val.iri, val.literal) in seen:
                    continue
                seen.add((val.iri, val.literal))
                self._value_idr(var, val, iid)

    def _create(self, tid, iid, b, el):
        word = TTL_CLASS.get(el['kind'], 'Goal')
        label = el['label'] or ''
        label = label.replace(tid, iid) if tid in label else '%s %s' % (word, iid)
        self.elements[iid] = {
            'id': iid, 'template': tid, 'kind': el['kind'],
            'statement': self._subst(el['statement'], b),
            'label': self._subst(label, b),
            'desc': self._subst(el['desc'], b),
            'comment': self._subst(el['comment'], b),
            'top': el.get('top'), 'away': el.get('away'), 'public': el.get('public'),
            # A truth value the author put on the placeholder is asserted of
            # every instance: "each flight stayed within the limits" is the
            # operator's word, and what the mechanisms then cast doubt on.
            'true': el.get('true'),
            'argument': self.tpl.arg_of.get(tid),
            # The spec's tags for the element, with the placeholders filled
            # in; a tag a binding leaves unfilled is not a tag.
            'tags': [t for t in (self._subst(x, b).strip() for x in self.spec.tags.get(tid, []))
                     if t and not PLACEHOLDER.search(t)],
        }
        self.order.append(iid)

    def _context(self, cid, owner_iid, b, owner_tid, rows=None):
        if cid in self.spec.leave:
            self._say('%s is left uninstantiated: %s' % (cid, self.spec.leave[cid]))
            return
        el = self.t.elements[cid]
        if not el.get('uninstantiated') and self.t is self.d:
            self.context.append((owner_iid, cid, None))
            return
        text = ' '.join(filter(None, [el['statement'], el['label'], el['desc'], el['comment']]))
        names = placeholders(text)
        unknown = [n for n, _f in names if n not in self.spec.variables]
        if unknown:
            self._say('%s mentions <%s>, which no variable binds -- not instantiated'
                      % (cid, '>, <'.join(unknown)))
            return
        names = names + [(v, None) for v in self._id_vars(cid) if (v, None) not in names]
        unbound = [n for n, f in names if f is None and n not in b]
        if unbound:
            # An optional context ("0..N justifications") whose words need a
            # value its owner does not bind takes it from the owner's rows:
            # one context per value among them, none when they carry none.
            # The response that justifies a claim is in the claim's rows.
            rel = self.t.relationships.get((owner_tid, 'inContextOf', cid)) or {}
            if rel.get('optional') and rows is not None:
                for nb, _r in self._groups(rows, unbound, b):
                    self._context(cid, owner_iid, nb, owner_tid)
                return
            self._say('%s needs <%s>, which %s does not bind -- not instantiated'
                      % (cid, '>, <'.join(unbound), owner_tid))
            return
        # A context is bound by the placeholders in its own words and id, not
        # by everything its owner binds: `<a>.<cy>.C1.1.<ct>`, "<control>
        # requirement description", is one context however many software
        # products of the cycle cite it. The owners that share the words share
        # the element; a hidden variable, which enters no words, does not
        # split it.
        mentioned = {n for n, _f in names}
        cb = {var: val for var, val in b.items() if var in mentioned}
        iid = self._id_for(cid, cb)
        self._claim(iid, cb, 'instances of %s' % cid)
        if iid not in self.elements:
            self._create(cid, iid, cb, el)
            for aid in self.tpl.artefacts.get(cid, []):
                self.refers.append((iid, self._artefact(aid, cb, cid)))
            for idr in self.tpl.idrs.get(cid, []):
                self._template_idr(idr, iid, cb)
            for var, val in cb.items():
                self._value_idr(var, val, iid)
        rel = self.t.relationships.get((owner_tid, 'inContextOf', cid)) or {}
        self.context.append((owner_iid, iid, rel.get('type')))

    def _artefact(self, aid, b, owner_tid):
        """The artefact an instance refers to: the template's artefact with its
        placeholders filled in, or the template artefact itself when it has
        none (then it is shared, as the author wrote it)."""
        art = self.t.artefacts[aid]
        names = placeholders(' '.join(filter(None, [art['label'], art['desc']])))
        if not names:
            return aid
        unknown = [n for n, _f in names if n not in self.spec.variables]
        unbound = [n for n, f in names if f is None and n not in b and n in self.spec.variables]
        if unknown or unbound:
            self._say('artefact %s mentions <%s>, which %s does not bind -- the '
                      'template artefact is referred to as it is'
                      % (aid, '>, <'.join(unknown + unbound), owner_tid))
            return aid
        # An artefact is bound by the placeholders in its own words, not by
        # everything its owner binds: "<evid_id>" is one file, however many
        # claims, years and software products cite it. They all refer to the
        # one artefact.
        mentioned = {n for n, _f in names}
        ab = {var: val for var, val in b.items() if var in mentioned}
        iid = self._id_for(aid, ab)
        self._claim(iid, ab, 'instances of artefact %s' % aid)
        if iid not in self.artefacts:
            items = [ab[v] for v in self.spec.variables
                     if v in ab and self.spec.variables[v].get('evidence') and ab[v].iri]
            self.artefacts[iid] = {
                'id': iid, 'template': aid,
                'label': self._subst(art['label'], ab),
                'desc': self._subst(art['desc'], ab),
                'items': items,
            }
        return iid

    def _template_idr(self, idr_id, owner_iid, b):
        idr = self.t.idrs[idr_id]
        names = placeholders(idr['label'])
        unknown = [n for n, _f in names if n not in self.spec.variables]
        unbound = [n for n, f in names if f is None and n not in b and n in self.spec.variables]
        if unknown or unbound:
            self._say('%s mentions <%s>, which its element does not bind -- not '
                      'instantiated' % (idr_id, '>, <'.join(unknown + unbound)))
            return
        # Like an artefact, a reference is bound by the placeholders in its
        # own words: one with none is one instance, shared by every instance
        # of the element it is attached to.
        mentioned = {n for n, _f in names}
        ab = {var: val for var, val in b.items() if var in mentioned}
        iid = self._id_for(idr_id, ab)
        self._claim(iid, ab, 'instances of %s' % idr_id)
        if iid not in self.idrs:
            self.idrs[iid] = {
                'id': iid, 'template': idr_id, 'placeholder': None, 'value': None,
                'label': self._subst(idr['label'], ab),
                'artefacts': [self._artefact(a, b, idr_id) for a in idr['artefacts']],
                'attached': [],
            }
        if owner_iid not in self.idrs[iid]['attached']:
            self.idrs[iid]['attached'].append(owner_iid)

    def _value_idr(self, var, val, iid):
        if val.is_default:
            return                                  # a stand-in, not a data item
        key = '%s:IDR.%s.%s' % (self.spec.prefix, var, val.key)
        if key not in self.idrs:
            if key in self.d.idrs or key in self.d.elements:
                raise InstantiationError('%s: the data reference id %r is already '
                                         'declared by the case' % (self.spec.name, key))
            self.idrs[key] = {
                'id': key, 'template': None, 'placeholder': var, 'value': val,
                'label': '%s = %s' % (var, val.display),
                'artefacts': [], 'attached': [],
            }
        if iid not in self.idrs[key]['attached']:
            self.idrs[key]['attached'].append(iid)

    def argument_id(self, aid):
        """The id of the argument the instances of template argument `aid` form."""
        return self.spec.argument_id or '%s-instantiated' % aid

    # -- what came out -------------------------------------------------------
    #: Notes beyond this many are counted, not listed: five hundred controls
    #: without a file yet are one fact, said once.
    NOTE_CAP = 25

    def report(self):
        kinds = {}
        for e in self.elements.values():
            kinds[e['kind']] = kinds.get(e['kind'], 0) + 1
        notes = list(self.notes)
        if len(notes) > self.NOTE_CAP:
            notes = notes[:self.NOTE_CAP] + ['... and %d more note(s) of the same kinds'
                                             % (len(notes) - self.NOTE_CAP)]
        return {
            'name': self.spec.name,
            'about': self.spec.about,
            'spec': self.spec.rel(self.spec.path),
            'anchor': self.spec.anchor,
            'pattern': self.spec.rel(self.spec.pattern_path) if self.spec.pattern_path else None,
            'rows': len(self.rows),
            'rows_file': self.spec.rel(self.spec.rows_path),
            'query': self.spec.rel(self.spec.query_path),
            'endpoint': bool(self.spec.endpoint),
            'elements': len(self.elements),
            'kinds': kinds,
            'artefacts': len(self.artefacts),
            'idrs': len(self.idrs),
            # The template's references to its data: what each selected.
            'references': [{
                'artefact': r.artefact, 'name': r.name, 'mechanism': 'M-%s-%s' % (self.spec.name, r.name),
                'label': r.label, 'about': r.about,
                'query': self.spec.rel(r.query_path), 'rows_file': self.spec.rel(r.rows_path),
                'fetched': r.artefact in self.references,
                'rows': len(self.references[r.artefact]['rows']) if r.artefact in self.references else None,
                'ran': self.references[r.artefact]['ran'] if r.artefact in self.references else '',
            } for r in self.spec.references],
            'arguments': sorted({self.argument_id(e['argument'])
                                 for e in self.elements.values() if e['argument']}),
            'notes': notes,
            'note_count': len(self.notes),
            'slice': 'assurance/built/instantiation-%s.ttl' % self.spec.name,
        }


def _same_binding(a, b):
    if set(a) != set(b):
        return False
    return all((a[k].iri, a[k].literal) == (b[k].iri, b[k].literal) for k in a)


def _describe(b):
    return ', '.join('%s=%s' % (k, v.iri or v.literal or v.display) for k, v in b.items())


_PATTERNS = {}


def load_template(spec):
    """The pattern the spec instantiates, read like a case file on its own;
    None when the spec instantiates the case's own template. Read once per
    file and change."""
    if not spec.pattern_path:
        return None
    import rdflib
    from builder import source
    stamp = os.path.getmtime(spec.pattern_path)
    hit = _PATTERNS.get(spec.pattern_path)
    if hit and hit[0] == stamp:
        return hit[1]
    g = rdflib.Graph()
    try:
        g.parse(spec.pattern_path, format='turtle')
        t = source.read_case([(spec.pattern_path, g)])
    except Exception as exc:
        raise InstantiationError('%s: the pattern %s is not readable (%s)'
                                 % (spec.name, spec.rel(spec.pattern_path), exc))
    _PATTERNS[spec.pattern_path] = (stamp, t)
    return t


def expand(declared, spec, rows, template=None):
    if template is None:
        template = load_template(spec)
    return Instantiation(spec, declared, rows, template).expand()


# ------------------------------------------------------------- the graph

def iri_for(ns, nid):
    """The IRI an instance gets: the case's namespace, the id with `:` and `.`
    as `_` -- the author's own convention (`rsc:RSC_2025_G1_1_Ledgerline` for
    `RSC.2025.G1.1.Ledgerline`)."""
    return ns + re.sub(r'[:.]', '_', nid)


def to_graph(inst: Instantiation):
    """The expansion as an OntoGSN ABox the case reader takes like any file."""
    import rdflib
    d, spec = inst.d, inst.spec
    GSN = rdflib.Namespace(config.GSN)
    HUB = rdflib.Namespace(config.HUB)
    SCHEMA = rdflib.Namespace(config.SCHEMA)
    g = rdflib.Graph(bind_namespaces='none')
    g.bind(getattr(d, 'prefix', '') or 'case', rdflib.Namespace(d.ns))
    g.bind('gsn', GSN)
    g.bind('hub', HUB)
    g.bind('schema', SCHEMA)
    g.bind('rdf', rdflib.RDF)
    g.bind('rdfs', rdflib.RDFS)
    g.bind('xsd', rdflib.XSD)
    for prefix, ns in spec.prefixes.items():
        if prefix not in ('gsn', 'schema', 'rdf', 'rdfs', 'xsd', 'owl'):
            g.bind(prefix, rdflib.Namespace(ns), override=False)
    lit = rdflib.Literal
    GA = rdflib.Namespace(GSNAUG)
    PROVNS = rdflib.Namespace(PROV)
    DCT = rdflib.Namespace('http://purl.org/dc/terms/')
    g.bind('gsnaug', GA)
    g.bind('prov', PROVNS)
    taken = set(d.id_of)
    minted = {}
    pat = inst.t
    named = set()

    def tiri(nid):
        """A template element's IRI. A pattern's is its own, outside the
        case; the slice names its id, so the reader can say what an
        instance instantiates."""
        if pat is d:
            return iri(nid)
        s = rdflib.URIRef(pat.iri_of[nid])
        if nid not in named:
            named.add(nid)
            g.add((s, SCHEMA.identifier, lit(nid)))
        return s

    def iri(nid):
        if nid in d.iri_of:
            return rdflib.URIRef(d.iri_of[nid])
        if nid not in minted:
            s = iri_for(d.ns, nid)
            if s in taken:
                raise InstantiationError('%s: the IRI <%s> minted for %r is already '
                                         'in use' % (spec.name, s, nid))
            taken.add(s)
            minted[nid] = rdflib.URIRef(s)
        return minted[nid]

    # -- the instantiated arguments ----------------------------------------
    by_arg = {}
    for iid, e in inst.elements.items():
        if e['argument']:
            by_arg.setdefault(e['argument'], []).append(iid)
    for aid, members in sorted(by_arg.items()):
        arg = pat.arguments[aid]
        nid = inst.argument_id(aid)
        s = iri(nid)
        g.add((s, rdflib.RDF.type, GSN.Argument))
        g.add((s, SCHEMA.identifier, lit(nid)))
        g.add((s, rdflib.RDFS.label, lit(spec.argument_label or '%s (instantiated)'
                                          % (arg['label'] or aid), lang='en')))
        if arg['statement']:
            g.add((s, GSN.statement, lit(arg['statement'])))
        g.add((s, SCHEMA.description, lit(
            'Instantiated from %s by tools/ac/instantiate.py, from the %d row(s) in %s.'
            % (aid, len(inst.rows), spec.rel(spec.rows_path)), lang='en')))
        if arg['type']:
            g.add((s, GSN.argumentType, lit(arg['type'])))
        for flag in ('structured', 'published', 'final'):
            if arg.get(flag) is not None:
                g.add((s, GSN[flag], lit(bool(arg[flag]))))
        g.add((s, GSN.instantiationOf, tiri(aid)))
        if pat is not d:
            # The pattern argument lives outside the case: the slice says it
            # is one (gsn:instantiationOf ranges over gsn:Pattern), and the
            # reader, which takes arguments by gsn:Argument, leaves it out.
            pa = tiri(aid)
            g.add((pa, rdflib.RDF.type, GSN.Template))
            if arg['label']:
                g.add((pa, rdflib.RDFS.label, lit(arg['label'], lang='en')))
            if arg.get('desc'):
                g.add((pa, SCHEMA.description, lit(arg['desc'])))
            for key, prop in (('intent', 'intent'), ('applicability', 'applicability')):
                if arg.get(key):
                    g.add((pa, GSN[prop], lit(arg[key], lang='en')))
        for iid in sorted(members, key=natural_key):
            g.add((s, GSN.contains, iri(iid)))
        mid = spec.argument_module or inst.tpl.module_of.get(aid)
        if mid and mid not in d.modules:
            raise InstantiationError('%s: the module %r the instances go into is not a '
                                     'module of the case' % (spec.name, mid))
        if mid:
            g.add((iri(mid), GSN.contains, s))
        if d.case:
            g.add((rdflib.URIRef(d.case['iri']), GSN.contains, s))

    # -- the elements ---------------------------------------------------------
    for iid in inst.order:
        e = inst.elements[iid]
        s = iri(iid)
        g.add((s, rdflib.RDF.type, GSN[TTL_CLASS.get(e['kind'], 'Goal')]))
        g.add((s, SCHEMA.identifier, lit(iid)))
        g.add((s, rdflib.RDFS.label, lit(e['label'], lang='en')))
        g.add((s, GSN.statement, lit(e['statement'])))
        if e['desc']:
            g.add((s, SCHEMA.description, lit(e['desc'], lang='en')))
        if e['comment']:
            g.add((s, rdflib.RDFS.comment, lit(e['comment'], lang='en')))
        for flag in ('top', 'away', 'public'):
            if e.get(flag) is not None:
                g.add((s, GSN[flag], lit(bool(e[flag]))))
        if e.get('true') is not None and e['kind'] == 'goal':
            g.add((s, GSN['true'], lit(bool(e['true']))))
        g.add((s, GSN.uninstantiated, lit(False)))
        g.add((s, HUB.instantiates, tiri(e['template'])))
        if e['argument']:
            g.add((s, GSN.instantiationOf, tiri(e['argument'])))
        for tag in e.get('tags') or []:
            g.add((s, GA.tag, lit(tag)))

    # -- the edges, each reified when the template reified its own ----------
    def edge(subj, pred, obj, rtype):
        g.add((iri(subj), GSN[pred], iri(obj)))
        if rtype:
            rid = 'R-%s-%s-%s' % (subj, pred, obj)
            r = iri(rid)
            g.add((r, rdflib.RDF.type, GSN.Relationship))
            g.add((r, SCHEMA.identifier, lit(rid)))
            g.add((r, rdflib.RDF.subject, iri(subj)))
            g.add((r, rdflib.RDF.predicate, GSN[pred]))
            g.add((r, rdflib.RDF.object, iri(obj)))
            g.add((r, GSN.relationshipType, lit(rtype)))

    for p, c, t in inst.support:
        edge(p, 'supportedBy', c, t)
    for o, c, t in inst.context:
        edge(o, 'inContextOf', c, t)
    for ch, t_, t in inst.challenges:
        edge(ch, 'challenges', t_, t)

    # -- artefacts and what refers to them -----------------------------------
    stores = {}
    for aid, art in inst.artefacts.items():
        s = iri(aid)
        g.add((s, rdflib.RDF.type, GSN.Artefact))
        g.add((s, SCHEMA.identifier, lit(aid)))
        g.add((s, rdflib.RDFS.label, lit(art['label'], lang='en')))
        if art['desc']:
            g.add((s, SCHEMA.description, lit(art['desc'], lang='en')))
        if art['template']:
            g.add((s, HUB.instantiates, tiri(art['template'])))
        for v in art['items']:
            g.add((s, HUB.dataItem, rdflib.URIRef(v.iri)))
            # Where the item is kept, when the rows say (a `<name>_path` column).
            if v.path:
                g.add((s, HUB.location, lit(v.path)))
            # Who made the item and when, when the rows say
            # (`<name>_creator`, `<name>_creator_label`, `<name>_created`).
            extra = v.extra or {}
            kind, who = extra.get('creator') or (None, '')
            if who:
                agent = rdflib.URIRef(who) if kind == 'uri' or '://' in who else                     rdflib.URIRef(iri_for(d.ns, 'agent-' + clean_key(who)))
                g.add((s, GA.generatedBy, agent))
                g.add((agent, rdflib.RDF.type, PROVNS.Agent))
                name = (extra.get('creator_label') or (None, ''))[1].strip() or                     _decoded(local_name(who))
                g.add((agent, rdflib.RDFS.label, lit(name)))
            _k, when = extra.get('created') or (None, '')
            if when:
                g.add((s, DCT.created, lit(when, datatype=rdflib.XSD.dateTime)
                       if re.match(r'^\d{4}-\d\d-\d\dT', when) else lit(when)))
            # The SHA-256 of the item's content, when the rows say
            # (`<name>_checksum`): what a later change of the file is found by.
            _k, digest = extra.get('checksum') or (None, '')
            if digest:
                g.add((s, SCHEMA.sha256, lit(digest.strip().lower())))
        st = art.get('storage')
        if st:
            if st['id'] not in stores:
                store = stores[st['id']] = iri(st['id'])
                g.add((store, rdflib.RDF.type, GA.System))
                g.add((store, SCHEMA.identifier, lit(st['id'])))
                g.add((store, rdflib.RDFS.label, lit(st['label'], lang='en')))
                if st['url']:
                    g.add((store, SCHEMA.url, lit(st['url'])))
            g.add((s, GA.storedIn, stores[st['id']]))
    for eid, aid in inst.refers:
        g.add((iri(eid), GSN.refersTo, iri(aid)))

    # -- the template's references to its data: the artefact the case
    #    declares gets the query as its mechanism and the result as its
    #    snippet (OntoGSN Augmentation) -------------------------------------
    for ref in spec.references:
        art = iri(ref.artefact)
        mid = 'M-%s-%s' % (spec.name, ref.name)
        m = iri(mid)
        g.add((m, rdflib.RDF.type, GA.Mechanism))
        g.add((m, rdflib.RDF.type, PROVNS.SoftwareAgent))
        g.add((m, rdflib.RDF.type, PROVNS.Agent))
        g.add((m, SCHEMA.identifier, lit(mid)))
        g.add((m, rdflib.RDFS.label, lit(ref.query_label or ref.label, lang='en')))
        if ref.about:
            g.add((m, SCHEMA.description, lit(ref.about, lang='en')))
        g.add((m, GA.automated, lit(True)))
        try:
            with open(ref.query_path, encoding='utf-8') as fh:
                query = fh.read()
        except OSError as exc:
            raise InstantiationError('%s: the query of the %s selection is not readable (%s)'
                                     % (spec.name, ref.name, exc))
        g.add((m, HUB.query, lit(query)))
        g.add((m, HUB.queryFile, lit(spec.rel(ref.query_path))))
        g.add((m, GA.script, lit(query)))
        if spec.endpoint:
            g.add((m, HUB.endpoint, lit(spec.endpoint)))
        g.add((art, GA.generableWith, m))
        res = inst.references.get(ref.artefact)
        if res:
            if res['ran']:
                g.add((m, HUB.ran, lit(res['ran'])))
            g.add((m, HUB.rows, lit(len(res['rows']))))
            g.add((art, GA.generatedWith, m))
            g.add((art, HUB.snippet, lit(_table(res['cols'], res['rows']))))
            if res['rows']:
                g.add((art, HUB.snippetTable, lit(_table_json(res['cols'], res['rows']))))
            g.add((art, HUB.items, lit(len(res['rows']))))

    # -- the data references ---------------------------------------------------
    for key, idr in inst.idrs.items():
        s = iri(key)
        g.add((s, rdflib.RDF.type, GSN.InstantiationDataReference))
        g.add((s, SCHEMA.identifier, lit(key)))
        g.add((s, rdflib.RDFS.label, lit(idr['label'], lang='en')))
        if idr['template']:
            g.add((s, HUB.instantiates, tiri(idr['template'])))
        for var in idr.get('selects') or []:
            g.add((s, HUB.selects, lit(var)))
        if idr['placeholder']:
            var = spec.variables[idr['placeholder']]
            val = idr['value']
            g.add((s, HUB.placeholder, lit(idr['placeholder'])))
            if val.iri:
                g.add((s, HUB.dataItem, rdflib.URIRef(val.iri)))
            else:
                dt = rdflib.URIRef(var['datatype_iri']) if var.get('datatype_iri') else None
                g.add((s, HUB.dataItem, lit(val.literal, datatype=dt)))
            if var.get('class_iri'):
                g.add((s, HUB.dataClass, rdflib.URIRef(var['class_iri'])))
            if var.get('property_iri'):
                g.add((s, HUB.dataProperty, rdflib.URIRef(var['property_iri'])))
        for aid in idr['artefacts']:
            g.add((s, GSN.refersTo, iri(aid)))
        for eid in idr['attached']:
            g.add((s, GSN.attachedTo, iri(eid)))
    return g


def serialize(inst: Instantiation, g=None):
    """The slice as Turtle, with a header that says where it came from."""
    g = g if g is not None else to_graph(inst)
    body = g.serialize(format='turtle')
    r = inst.report()
    header = (
        '# Instances of the template under %s -- GENERATED by tools/ac/instantiate.py\n'
        '# from %s and the %d row(s) in %s, %s.\n'
        '#\n'
        '# Do not edit: change the rows (or re-fetch them with the query in %s)\n'
        '# and rebuild. %d element(s), %d artefact(s), %d data reference(s).\n'
        % (r['anchor'], r['spec'], r['rows'], r['rows_file'],
           datetime.datetime.now().replace(microsecond=0).isoformat(),
           r['query'], r['elements'], r['artefacts'], r['idrs']))
    for ref in r['references']:
        header += ('# reference: %s is the %s selection, %s%s\n'
                   % (ref['artefact'], ref['name'], ref['query'],
                      (', %d row(s) fetched %s' % (ref['rows'], ref['ran'])) if ref['fetched']
                      else ' (not fetched yet)'))
    for note in r['notes']:
        header += '# note: %s\n' % note
    return header + '\n' + body.rstrip() + '\n'


# ----------------------------------------------------------------- the inputs

class Instantiated(NamedTuple):
    """One spec's expansion, ready for the case reader."""

    path: str          # the spec file -- what the build names as the source
    graph: object      # the rdflib Graph the reader takes as a case file
    instantiation: Instantiation


def gather(instantiation_dir, declared):
    """Expand every spec against the declared case. Raises InstantiationError."""
    out = []
    for spec in load_specs(instantiation_dir):
        rows = load_rows(spec)
        inst = expand(declared, spec, rows)
        out.append(Instantiated(spec.path, to_graph(inst), inst))
    return out


# -------------------------------------------------------------- fetching rows

def fetch_rows(spec, endpoint=None, timeout=60):
    """Run the spec's query against a SPARQL endpoint. Returns the SPARQL
    JSON results text."""
    return run_query(spec, spec.query_path, endpoint=endpoint, timeout=timeout)


def fetch_references(spec, endpoint=None, timeout=60):
    """Run every reference query of the spec and keep each result beside it,
    with the time it ran and what it ran against. Returns {artefact id: rows}."""
    from app import hublib
    out = {}
    for ref in spec.references:
        text = run_query(spec, ref.query_path, endpoint=endpoint, timeout=timeout)
        data = json.loads(text)
        data['ran'] = datetime.datetime.now().replace(microsecond=0).isoformat()
        data['endpoint'] = endpoint or spec.endpoint
        hublib.write_atomic(ref.rows_path, json.dumps(data, ensure_ascii=False, indent=1) + '\n')
        out[ref.artefact] = len((data.get('results') or {}).get('bindings') or [])
    return out


def run_query(spec, query_path, endpoint=None, timeout=60):
    """Run one query file of the spec against a SPARQL endpoint over HTTP.
    Returns the SPARQL JSON results text."""
    try:
        with open(query_path, encoding='utf-8') as fh:
            query = fh.read()
    except OSError as exc:
        raise InstantiationError('%s: no query to run (%s)' % (spec.name, exc))
    endpoint = endpoint or spec.endpoint
    if not endpoint:
        raise InstantiationError('%s: no endpoint -- give --endpoint URL, '
                                 'or put "endpoint" in %s'
                                 % (spec.name, os.path.basename(spec.path)))
    # A knowledge graph kept as a Turtle file (relative to the root) is
    # served for the query.
    from builder import kg_endpoint
    endpoint = kg_endpoint.resolve(endpoint, os.path.dirname(os.path.dirname(spec.dir)))
    import urllib.error
    import urllib.request
    req = urllib.request.Request(
        endpoint, data=query.encode('utf-8'), method='POST',
        headers={'Content-Type': 'application/sparql-query; charset=utf-8',
                 'Accept': 'application/sparql-results+json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode('utf-8')
    except urllib.error.HTTPError as exc:
        raise InstantiationError('%s: %s answered %d %s' % (spec.name, endpoint,
                                                           exc.code, exc.reason))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise InstantiationError('%s: could not reach %s (%s)' % (spec.name, endpoint,
                                                                 getattr(exc, 'reason', exc)))
    try:
        data = json.loads(text)
    except ValueError:
        raise InstantiationError('%s: %s did not answer with SPARQL JSON results'
                                 % (spec.name, endpoint))
    if not isinstance(data, dict) or not isinstance(data.get('results'), dict):
        raise InstantiationError('%s: %s did not answer with SPARQL JSON results'
                                 % (spec.name, endpoint))
    return text


def write_rows(spec, text):
    """The rows file, written whole. Returns the row count."""
    from app import hublib
    data = json.loads(text)
    rows = normalize_rows(spec, data)                 # refuse what cannot be read
    hublib.write_atomic(spec.rows_path, json.dumps(data, ensure_ascii=False, indent=1) + '\n')
    return len(rows)
