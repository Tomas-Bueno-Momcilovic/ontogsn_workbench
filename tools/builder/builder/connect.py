"""Connecting the case to the domain ontology -- the OntoGSN Augmentation.

The template and its instances say what is claimed. The knowledge graph knows
things GSN deliberately leaves out: who is responsible for a control, what the
reviewers said about the evidence, which tool fetches a piece of evidence and
which rule checks it. The OntoGSN Augmentation (gsnaug:) names those links,
and this module derives them with SPARQL rules.

The truth files, in assurance/connections/, beside argument/ and instantiation/:

    connections/<name>.json          one connection: a rule or an evidence set
    connections/RQ-RSC-<name>_fetch.rq  (rule) CONSTRUCT run against the knowledge
                                     graph: the facts the rule needs
    connections/RL-RSC-<name>.rq     (rule) CONSTRUCT run at build time over the
                                     case joined with those facts: what it derives
    connections/<name>.facts.ttl     (rule) the fetched facts
    connections/<name>.<mech>.rq     (evidence) one SPARQL mechanism each
    connections/<name>.<summary>.rq  (summary) one SPARQL query each
    connections/<name>.results.json  (evidence, summary) what the queries returned

Three kinds of connection:

  * a **summary** gives a context the artefact it refers to: the result of
    one SPARQL query over the knowledge graph, kept as a table. A context the
    case file declares gets one artefact; a template context gets one per
    value its instances are bound to (per year, software, audit type,
    control), and the instances bound to the same value share it. The query
    is the mechanism the artefact is generated with;
  * a **rule** joins the case with the knowledge graph. The join point is the
    data references the instantiation wrote: an instance that is bound to a
    procedure carries `hub:dataItem <procedure>`, and the rule reaches from
    there into the facts. Rule 1.1 derives `gsnaug:ownedBy` from the
    procedure's responsible person; rule 1.2 derives a `gsnaug:Issue` of type
    revise from a GRC statement that was rejected;
  * an **evidence set** attaches evidence mechanisms to one control's claims:
    retrieval mechanisms (a script, a SPARQL query) that fetch the evidence,
    check mechanisms (SPARQL queries answering TRUE or FALSE per item)
    that check it. The set makes one solution and one artefact per target
    claim, hangs the mechanisms off the artefact as the augmentation wants,
    and raises a revise issue against the claim for every item a check
    answered FALSE. A check mechanism says what it decides
    (gsnaug:decides): "truth", which rule group truth_from_report reads, "validity", which rule group
    validity_from_report reads, or both.

The items a retrieval returned are the artefact's parts, each an artefact in
its own right; the solution then refers to the parts alone, else to the
artefact. The rows a generation mechanism returned are the artefact itself,
kept as its table (hub:snippet), and make no parts. What a check found is a
report: one sh:ValidationReport per check
mechanism and per part it examined (or over the artefact, when there are no
parts), in the form a SHACL engine writes (sh:conforms, one sh:result per
item that failed), with the two PROV links the augmentation reads
(prov:wasGeneratedBy the mechanism, prov:used the part or the artefact) and a
prov:generatedAtTime. The solution's truth value is never set here by hand.

After both, the augmentation's own rules run (vendored under
vendor/ontogsn/augmentation/rules; a copy under process/ontogsn/augmentation/rules
replaces the vendored rule of the same name): a revise issue against a goal or a
solution becomes a true goal that challenges it (rule group revise_issue_challenges), a resolve issue defeats
it (rule group resolve_issue_defeats), a part inherits what checks its artefact (RL-AUG-part_inherits_checkable_with), and the newest
report a mechanism that decides truth left over an artefact or a part decides
the solution that refers to it -- conforming makes it true, failing makes it
not true (rule group truth_from_report). A mechanism that decides validity sets gsn:valid the same way (rule group validity_from_report).
The goal an issue becomes takes the issue's description as its statement, and
the contexts of what it challenges, when it has none (rule group issue_goal). The
hub's roll-up then does what it always does: a challenge that stands puts the
target in doubt, a solution that is not true weakens the claim above it.

Nothing here writes into argument/ or instantiation/. The derived triples are
read as one more case file, so they reach the TTL, the viewer, the worklist
and the graph the way everything else does.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import re
from typing import NamedTuple

from ac import config
from builder.instantiate import BASE_PREFIXES, clean_key, iri_for
from ac.rules import (  # noqa: F401
    AUGMENTATION_DIR, LOCAL_RULES_DIR, RULES_DIR, in_order, rule_order, rule_paths)
from builder.source import local_name, natural_key

GSNAUG = 'https://w3id.org/OntoGSN/augmentation#'
PROV = 'http://www.w3.org/ns/prov#'
DCTERMS = 'http://purl.org/dc/terms/'
SHACL = 'http://www.w3.org/ns/shacl#'

PREFIXES = dict(BASE_PREFIXES)
PREFIXES.update({'gsnaug': GSNAUG, 'prov': PROV, 'dcterms': DCTERMS, 'sh': SHACL,
                 'hub': config.HUB})

#: The augmentation has one class of mechanism; its role for an artefact is
#: the property that names it. Each role has two: what the artefact CAN be
#: fetched, checked or produced with, and what it WAS, once the mechanism ran.
MECHANISM_CLASS = 'Mechanism'
#: What a check mechanism decides about the solution (gsnaug:decides).
DECIDES = ('truth', 'validity')
MECHANISM_LINK = {
    'retrieval': ('retrievableWith', 'retrievedWith'),
    'check': ('checkableWith', 'checkedWith'),
    'generation': ('generableWith', 'generatedWith'),
}
RESULTS_SUFFIX = '.results.json'
FACTS_SUFFIX = '.facts.ttl'
_PARAM = re.compile(r'\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}')


class ConnectError(Exception):
    """A spec, a facts file, a results file or a rule that cannot be honoured.
    Fatal to the build: nothing is written, the previous case stands."""


# ------------------------------------------------------------------- the specs

class Spec:
    def __init__(self, path, data):
        if not isinstance(data, dict):
            raise ConnectError('%s: a connection is a JSON object' % os.path.basename(path))
        self.path = os.path.abspath(path)
        self.dir = os.path.dirname(self.path)
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.kind = str(data.get('kind') or '').strip()
        if self.kind not in ('rule', 'evidence', 'summary'):
            raise ConnectError('%s: "kind" is "rule", "evidence" or "summary"' % self.name)
        self.about = str(data.get('about') or '').strip()
        self.endpoint = str(data.get('endpoint') or '').strip() or None
        self.prefixes = dict(PREFIXES)
        for k, v in (data.get('prefixes') or {}).items():
            self.prefixes[str(k)] = str(v)
        self.parameters = {str(k): v for k, v in (data.get('parameters') or {}).items()}
        # For the Links tab: a rule says which knowledge-graph property its
        # derived link stands for ({"from": "procedure", "property":
        # "nf:hasResponsiblePerson", "to": "owner"}); an evidence set says
        # how the items two mechanisms retrieve relate ({"from": "pull-requests",
        # "property": "nf:targetBranch", "to": "branch-policies"}).
        self.links = [dict(link or {}) for link in (data.get('links') or [])]

    def expand(self, term):
        term = str(term).strip()
        if term.startswith('<') and term.endswith('>'):
            return term[1:-1]
        if '://' in term or term.startswith('urn:'):
            return term
        if ':' in term:
            prefix, rest = term.split(':', 1)
            if prefix in self.prefixes:
                return self.prefixes[prefix] + rest
        raise ConnectError('%s: %r is neither an IRI nor a CURIE in a declared prefix'
                           % (self.name, term))

    def substitute(self, text):
        """`{{name}}` in a query becomes the parameter: an IRI or CURIE in
        angle brackets, anything else as it is."""
        def rep(m):
            key = m.group(1)
            if key not in self.parameters:
                raise ConnectError('%s: the query names {{%s}}, which the spec does not '
                                   'give under "parameters"' % (self.name, key))
            val = self.parameters[key]
            if isinstance(val, str) and (':' in val or '://' in val):
                try:
                    return '<%s>' % self.expand(val)
                except ConnectError:
                    return val
            return str(val)
        return _PARAM.sub(rep, text)

    def rel(self, path):
        root = os.path.dirname(self.dir)
        try:
            return os.path.relpath(path, root).replace('\\', '/')
        except ValueError:
            return path

    def read(self, path, what):
        try:
            with open(path, encoding='utf-8') as fh:
                return fh.read()
        except OSError as exc:
            raise ConnectError('%s: no %s (%s)' % (self.name, what, exc))


class RuleSpec(Spec):
    def __init__(self, path, data):
        super().__init__(path, data)
        slug = re.sub(r'[.-]', '_', self.name)
        self.fetch_path = os.path.join(self.dir, str(data.get('fetch') or 'RQ-RSC-%s_fetch.rq' % slug))
        self.rule_path = os.path.join(self.dir, str(data.get('rule') or 'RL-RSC-%s.rq' % slug))
        self.facts_path = os.path.join(self.dir, str(data.get('facts') or self.name + FACTS_SUFFIX))


class Mechanism(NamedTuple):
    id: str                 # the short id inside the set
    kind: str               # retrieval | check | generation
    label: str
    about: str
    query_path: str | None  # a SPARQL mechanism
    path: str | None        # a script or a file -- named, never run
    automated: bool | None
    instance: str           # the result column that names the item
    outcome: str            # (check) the boolean column
    label_var: str          # the result column with the item's words
    text_var: str           # (retrieval) the result column with what the item holds: the part's snippet
    issue: str              # (check) the words of the issue a FALSE raises
    script: str             # the text that carries a script mechanism out
    executed: str           # when a script mechanism ran, if it did (did-form)
    requires: list          # what it needs in order to run (IRIs): dcterms:requires
    decides: tuple = ()     # (check) "truth", "validity" or both: gsnaug:decides
    program_path: str | None = None  # a Python program the fetch runs (see run_program)
    args: tuple = ()        # (program) the arguments the spec gives it


def runnable_of(m):
    """Whether the hub runs the mechanism itself: a SPARQL query, or a
    Python program. A script it only names (`path`) never runs here."""
    return bool(m.query_path or m.program_path)


def run_program(spec, m, root, timeout=120):
    """Run a mechanism that is a Python program, as the fetch runs a query.

    The program is called as `python <program> --root <root> --endpoint
    <endpoint> <args...>` from the root, where <endpoint> is the spec's
    endpoint as written (a folder of the root, for a local ontology). It
    reads what it needs itself and prints SPARQL JSON results on stdout:
    {"head": {"vars": [...]}, "results": {"bindings": [...]}}, one binding
    per item, as a query would. Returns that document."""
    import subprocess
    import sys
    cmd = [sys.executable, m.program_path, '--root', root,
           '--endpoint', spec.endpoint or ''] + list(m.args)
    try:
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True,
                              encoding='utf-8', timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ConnectError('%s: the program of mechanism %s did not run (%s)'
                           % (spec.name, m.id, exc))
    if proc.returncode != 0:
        raise ConnectError('%s: the program of mechanism %s failed (exit %d): %s'
                           % (spec.name, m.id, proc.returncode,
                              (proc.stderr or proc.stdout or '').strip()[-400:]))
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get('results'), dict):
        raise ConnectError('%s: the program of mechanism %s did not print SPARQL JSON '
                           'results' % (spec.name, m.id))
    return data


class Target(NamedTuple):
    key: str
    match: dict             # placeholder -> value the goal's data references must carry
    solution: dict          # {id, statement}
    artefact: dict          # {id, label, desc}
    retrieval: list
    check: list
    generation: list
    generated_from: str     # an element id or an IRI the artefact was drawn from
    item_var: str           # (wildcard target) the placeholder the items are keyed on
    parts: dict | None = None  # the query that lists the artefact's parts: no mechanism


class EvidenceSpec(Spec):
    def __init__(self, path, data):
        super().__init__(path, data)
        self.results_path = os.path.join(self.dir, str(data.get('results') or self.name + RESULTS_SUFFIX))
        st = data.get('storage') or {}
        self.storage = {'id': str(st.get('id') or 'Store-%s' % self.name),
                        'label': str(st.get('label') or 'the knowledge graph'),
                        'url': str(st.get('url') or self.endpoint or '')}
        # Who the issues a check raises rest with, when the spec says.
        self.held_by = self.expand(data['held_by']) if data.get('held_by') else None
        self.mechanisms = {}
        for mid, m in (data.get('mechanisms') or {}).items():
            m = dict(m or {})
            kind = str(m.get('kind') or '')
            if kind not in MECHANISM_LINK:
                raise ConnectError('%s: mechanism %s has kind %r; it is retrieval, '
                                   'check or generation' % (self.name, mid, kind))
            decides = m.get('decides') or []
            decides = [decides] if isinstance(decides, str) else list(decides)
            if kind == 'check' and (not decides or any(d not in DECIDES for d in decides)):
                raise ConnectError('%s: check mechanism %s says what it decides: "decides" '
                                   'is "truth", "validity" or both (the rule groups truth_from_report and validity_from_report read '
                                   'no report of a mechanism that decides nothing)' % (self.name, mid))
            if kind != 'check' and decides:
                raise ConnectError('%s: mechanism %s is a %s mechanism; only a check '
                                   'mechanism decides' % (self.name, mid, kind))
            if not re.match(r'^[A-Za-z][A-Za-z0-9_-]*$', str(mid)):
                raise ConnectError('%s: %r is not a mechanism id' % (self.name, mid))
            query = m.get('query')
            program = m.get('program')
            if query and program:
                raise ConnectError('%s: mechanism %s names a query and a program; it is '
                                   'one or the other' % (self.name, mid))
            if program and not str(program).endswith('.py'):
                raise ConnectError('%s: mechanism %s: a program is a Python file (.py), '
                                   'not %r' % (self.name, mid, program))
            self.mechanisms[str(mid)] = Mechanism(
                id=str(mid), kind=kind, label=str(m.get('label') or mid),
                about=str(m.get('about') or ''),
                query_path=os.path.join(self.dir, str(query)) if query else None,
                path=str(m['path']) if m.get('path') else None,
                automated=(bool(m['automated']) if 'automated' in m else None),
                instance=str(m.get('instance') or 'item'),
                outcome=str(m.get('outcome') or 'outcome'),
                label_var=str(m.get('label_var') or 'label'),
                text_var=str(m.get('text_var') or ''),
                issue=str(m.get('issue') or 'A check answered FALSE for {label}'),
                script=str(m.get('script') or ''),
                executed=str(m.get('executed') or ''),
                requires=[self.expand(t) for t in (m.get('requires') or [])],
                decides=tuple(decides),
                program_path=os.path.join(self.dir, str(program)) if program else None,
                args=tuple(str(a_) for a_ in (m.get('args') or [])),
            )
        self.targets = {}
        for key, t in (data.get('targets') or {}).items():
            t = dict(t or {})
            match = {str(k): str(v) for k, v in (t.get('match') or {}).items()}
            if not match:
                raise ConnectError('%s: target %s has no "match" -- the placeholders and '
                                   'values the claim\'s data references must carry'
                                   % (self.name, key))
            sol = dict(t.get('solution') or {})
            art = dict(t.get('artefact') or {})
            wild = [k for k, v in match.items() if v == '*']
            if wild and (sol.get('existing') or art.get('existing')):
                raise ConnectError('%s: target %s matches every value of <%s>; an existing '
                                   'solution or artefact is one element, named by its id'
                                   % (self.name, key, '>, <'.join(wild)))
            for what, d_ in (('solution', sol), ('artefact', art)):
                probe = _fill_id(str(d_.get('id') or ''), {k: 'x' for k in wild})
                if not probe or not config.ID_SHAPE.match(probe):
                    raise ConnectError('%s: target %s needs a usable "%s" id'
                                       % (self.name, key, what))
                if wild and _fill_id(str(d_['id']), {k: 'x' for k in wild}) == str(d_['id']):
                    raise ConnectError('%s: target %s matches every value of <%s>, so its '
                                       '"%s" id must carry {%s} to tell the instances apart'
                                       % (self.name, key, '>, <'.join(wild), what, wild[0]))
            for role in ('retrieval', 'check', 'generation'):
                for mid in t.get(role) or []:
                    if mid not in self.mechanisms:
                        raise ConnectError('%s: target %s names mechanism %r, which the '
                                           'spec does not declare' % (self.name, key, mid))
                    if self.mechanisms[mid].kind != role:
                        raise ConnectError('%s: mechanism %s is a %s mechanism, listed '
                                           'under %s' % (self.name, mid,
                                                         self.mechanisms[mid].kind, role))
            item_var = str(t.get('item_var') or (wild[0] if wild else ''))
            # The parts of the artefact may be known without any mechanism:
            # the knowledge graph says what the artefact is made of (each
            # excerpt of a policy file). The query that lists them is no
            # retrieval; it runs with the set and only names the parts.
            parts = None
            if t.get('parts'):
                p_ = t['parts'] if isinstance(t['parts'], dict) else {'query': t['parts']}
                if not p_.get('query'):
                    raise ConnectError('%s: target %s: "parts" names the query that lists '
                                       'the parts' % (self.name, key))
                parts = {'query_path': os.path.join(self.dir, str(p_['query'])),
                         'instance': str(p_.get('instance') or 'item'),
                         'label_var': str(p_.get('label_var') or 'label'),
                         # The column with what a part holds, word for word
                         # (the text of an excerpt): the part's hub:snippet.
                         'text_var': str(p_.get('text_var') or '')}
            self.targets[str(key)] = Target(
                key=str(key), match=match, solution=sol, artefact=art,
                retrieval=list(t.get('retrieval') or []),
                check=list(t.get('check') or []),
                generation=list(t.get('generation') or []),
                generated_from=str(t.get('generated_from') or ''),
                item_var=item_var, parts=parts)
        if not self.targets:
            raise ConnectError('%s: an evidence set names at least one target' % self.name)


class Summary(NamedTuple):
    id: str
    contexts: list          # declared context ids, or template context ids when `by` is set
    by: str | None          # the placeholder the instances are bound by; also its result column
    artefact: str           # the artefact id, carrying {by} when `by` is set
    label: str
    about: str
    title: str              # the artefact's label, from the first row's columns ({column}), or every row's ({column+})
    description: str        # its description, the same way
    columns: list           # the result columns shown, in order (default: all but `by`)
    layout: str             # table | matrix | list | none (title and description, no table)
    matrix: dict            # (matrix) {row, column, value}: the columns that pivot
    row_names: list         # (list) a name per row, in order
    limit: int              # rows shown in the snippet


class SummarySpec(Spec):
    """A summary: one artefact per context, holding the result of a query.
    Each summary's query is a generation mechanism, the artefact being what
    it generates; the results file is the same SPARQL JSON per query an
    evidence set keeps."""

    def __init__(self, path, data):
        super().__init__(path, data)
        self.results_path = os.path.join(self.dir, str(data.get('results') or self.name + RESULTS_SUFFIX))
        st = data.get('storage') or {}
        self.storage = {'id': str(st.get('id') or 'Store-%s' % self.name),
                        'label': str(st.get('label') or 'the knowledge graph'),
                        'url': str(st.get('url') or self.endpoint or '')}
        self.mechanisms = {}
        self.summaries = {}
        for sid, s in (data.get('summaries') or {}).items():
            s = dict(s or {})
            if not re.match(r'^[A-Za-z][A-Za-z0-9_-]*$', str(sid)):
                raise ConnectError('%s: %r is not a summary id' % (self.name, sid))
            ctx = s.get('context')
            contexts = [str(c) for c in (ctx if isinstance(ctx, list) else [ctx]) if c]
            if not contexts:
                raise ConnectError('%s: summary %s names no "context" -- the context id, or '
                                   'the template context id with "by"' % (self.name, sid))
            if not s.get('query'):
                raise ConnectError('%s: summary %s names no "query"' % (self.name, sid))
            by = str(s['by']) if s.get('by') else None
            art = str(s.get('artefact') or '')
            probe = _fill_id(art, {by: 'x'} if by else {})
            if not probe or not config.ID_SHAPE.match(probe):
                raise ConnectError('%s: summary %s needs a usable "artefact" id' % (self.name, sid))
            if by and probe == art:
                raise ConnectError('%s: summary %s is bound by <%s>, so its "artefact" id must '
                                   'carry {%s} to tell the artefacts apart' % (self.name, sid, by, by))
            layout = str(s.get('layout') or 'table')
            if layout not in ('table', 'matrix', 'list', 'none'):
                raise ConnectError('%s: summary %s has layout %r; it is table, matrix, list or '
                                   'none (the title and description alone)' % (self.name, sid, layout))
            matrix = {str(k): str(v) for k, v in (s.get('matrix') or {}).items()}
            if layout == 'matrix' and not all(matrix.get(k) for k in ('row', 'column', 'value')):
                raise ConnectError('%s: summary %s is a matrix and needs "matrix": {row, column, '
                                   'value} naming the result columns' % (self.name, sid))
            label = str(s.get('label') or sid)
            # The artefact is named by `label` (or `title`); the query that
            # makes it by what it does, `query_label`.
            query_label = str(s.get('query_label') or label)
            about = str(s.get('about') or '')
            self.summaries[str(sid)] = Summary(
                id=str(sid), contexts=contexts, by=by, artefact=art, label=label, about=about,
                title=str(s.get('title') or ''), description=str(s.get('description') or ''),
                columns=[str(c) for c in (s.get('columns') or [])], layout=layout, matrix=matrix,
                row_names=[str(n) for n in (s.get('row_names') or [])],
                limit=int(s.get('limit') or 80))
            self.mechanisms[str(sid)] = Mechanism(
                id=str(sid), kind='generation', label=query_label, about=about,
                query_path=os.path.join(self.dir, str(s['query'])), path=None,
                automated=True, instance=by or 'item', outcome='outcome', label_var='label', text_var='',
                issue='', script='', executed='',
                requires=[self.expand(t) for t in (s.get('requires') or [])])
        if not self.summaries:
            raise ConnectError('%s: a summary connection names at least one summary' % self.name)


_FIELD = re.compile(r'\{([A-Za-z_][A-Za-z0-9_]*)\}')


def _fill_id(template, keys):
    """`Sn-F.{flight}` with the bound value's id key in place of `{flight}`.
    `{items}` is left for the statement to fill."""
    return _FIELD.sub(lambda m: keys.get(m.group(1), m.group(0)), template)


def load_specs(connections_dir):
    if not connections_dir or not os.path.isdir(connections_dir):
        return []
    specs = []
    for name in sorted(os.listdir(connections_dir)):
        if not name.endswith('.json') or name.endswith(RESULTS_SUFFIX):
            continue
        path = os.path.join(connections_dir, name)
        try:
            with open(path, encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError) as exc:
            raise ConnectError('%s: not readable as JSON (%s)' % (name, exc))
        kind = (data or {}).get('kind') if isinstance(data, dict) else None
        cls = {'evidence': EvidenceSpec, 'summary': SummarySpec}.get(kind, RuleSpec)
        specs.append(cls(path, data))
    return specs


# ----------------------------------------------------------------- the graphs

def _rdflib():
    import rdflib
    return rdflib


def _union(declared):
    rdflib = _rdflib()
    g = rdflib.Graph()
    for dg in declared.graphs:
        for t in dg:
            g.add(t)
    return g


def _bind(g, spec):
    rdflib = _rdflib()
    for prefix, ns in spec.prefixes.items():
        g.bind(prefix, rdflib.Namespace(ns), override=False)
    g.bind(_PREFIX_CACHE.get(spec.path, 'case'), rdflib.Namespace(spec_ns(spec)),
           override=True, replace=True)


_NS_CACHE = {}
#: The prefix the case files bind to the case namespace, per spec.
_PREFIX_CACHE = {}


def spec_ns(spec):
    return _NS_CACHE.get(spec.path, config.NS_DEFAULT)


def _argument_of(declared):
    """Element IRI -> the IRI of the argument that contains it."""
    out = {}
    for arg in declared.arguments.values():
        for iri in arg['contains']:
            out.setdefault(iri, arg['iri'])
    return out


def _place_with_targets(declared, out):
    """Everything `out` raised against or hung under an element goes into
    that element's argument, so the viewer can say which module and argument
    an issue or a derived solution belongs to."""
    rdflib = _rdflib()
    GA = rdflib.Namespace(GSNAUG)
    GSN = rdflib.Namespace(config.GSN)
    arg_of = _argument_of(declared)
    placed = 0
    pairs = [(s, o) for s, o in out.subject_objects(GA.raisedAgainst)]
    pairs += [(o, s) for s, o in out.subject_objects(GSN.supportedBy)
              if str(s) in declared.id_of and str(o) not in declared.id_of]
    # A context a rule gives an element (the requirement a control claim
    # answers) goes into the element's argument too.
    pairs += [(o, s) for s, o in out.subject_objects(GSN.inContextOf)
              if str(s) in declared.id_of and str(o) not in declared.id_of]
    for new, target in pairs:
        # An argument contains GSN elements. A revise or resolve issue is one
        # once rule group revise_issue_challenges or resolve_issue_defeats has made it a goal; a clarify issue is an ask
        # alone and stays outside the argument, on its target.
        if not any((new, rdflib.RDF.type, GSN[cls]) in out
                   for cls in ('Goal', 'Solution', 'Strategy', 'Context')):
            continue
        arg = arg_of.get(str(target))
        if arg and (rdflib.URIRef(arg), GSN.contains, new) not in out:
            out.add((rdflib.URIRef(arg), GSN.contains, new))
            placed += 1
    return placed


def apply_issue_rules(data, out, retire_from=None):
    """The augmentation's rules, as the vendored SPARQL
    updates, over the case plus what was derived so far, to a fixpoint.
    Whatever they add goes into `out`. Returns the number of triples added.

    The rule group truth_from_report deletes a solution's old truth value before it writes the new one, so
    a status flips rather than accumulates. The old value may sit in another
    slice -- an evidence set's, when a tester's later report in the audit
    overrides it -- so what the rules deleted is taken out of `out` and of
    every graph in `retire_from` (the case files as read so far), and the
    built case never carries two values for one solution."""
    rdflib = _rdflib()
    updates = []
    for path in rule_paths():
        with open(path, encoding='utf-8') as fh:
            updates.append((os.path.basename(path), fh.read()))
    if not updates:
        return 0
    work = rdflib.Graph()
    for t in data:
        work.add(t)
    for t in out:
        work.add(t)
    before = set(work)
    # RL-AUG-conforming_part_report_confirms_solution reads what RL-AUG-part_inherits_checkable_with wrote (a part inherits a mechanism, and a report over
    # the part then counts), so the set runs until a round adds nothing. Ten
    # rounds is far past what the rules need. rdflib's own join order makes
    # a cross product of the typed patterns of rule group truth_from_report; the greedy order follows the
    # shared variables instead (ac.sparql_order).
    from ac.sparql_order import greedy_order
    with greedy_order():
        for _round in range(10):
            size = len(work)
            for name, text in updates:
                try:
                    work.update(text)
                except Exception as exc:
                    raise ConnectError('the augmentation rule %s failed (%s)' % (name, exc))
            if len(work) == size:
                break
    added = 0
    for t in work:
        if t not in before:
            out.add(t)
            added += 1
    for t in before - set(work):
        out.remove(t)
        for g in retire_from or []:
            g.remove(t)
    return added


# ------------------------------------------------------------------ rules

def apply_rule(declared, spec: RuleSpec):
    """The rule's CONSTRUCT over the case joined with the fetched facts, then
    the augmentation's own rules over the result."""
    rdflib = _rdflib()
    _NS_CACHE[spec.path] = declared.ns
    _PREFIX_CACHE[spec.path] = getattr(declared, 'prefix', '') or 'case'
    report = {'name': spec.name, 'kind': 'rule', 'about': spec.about,
              'spec': spec.rel(spec.path), 'facts_file': spec.rel(spec.facts_path),
              'fetched': os.path.exists(spec.facts_path),
              'endpoint': bool(spec.endpoint),
              'facts': 0, 'derived': 0, 'issues': 0, 'owners': 0, 'challenges': 0,
              'notes': [], 'slice': 'assurance/built/connection-%s.ttl' % spec.name}
    data = _union(declared)
    if os.path.exists(spec.facts_path):
        facts = rdflib.Graph()
        try:
            facts.parse(spec.facts_path, format='turtle')
        except Exception as exc:
            raise ConnectError('%s: %s is not readable as Turtle (%s)'
                               % (spec.name, os.path.basename(spec.facts_path), exc))
        report['facts'] = len(facts)
        for t in facts:
            data.add(t)
    else:
        report['notes'].append('no facts fetched yet for %s (%s) -- run `python hub.py '
                               'connect --fetch %s`' % (spec.name, spec.rel(spec.facts_path),
                                                        spec.name))
    out = rdflib.Graph()
    _bind(out, spec)
    rule = spec.substitute(spec.read(spec.rule_path, 'rule query'))
    try:
        res = data.query(rule)
    except Exception as exc:
        raise ConnectError('%s: the rule query failed (%s)' % (spec.name, exc))
    for t in res:
        out.add(t)
    report['derived'] = len(out)
    report['owners'] = len(set(out.subjects(rdflib.URIRef(GSNAUG + 'ownedBy'), None)))
    report['issues'] = len(set(out.subjects(rdflib.RDF.type, rdflib.URIRef(GSNAUG + 'Issue'))))
    report['challenges'] = apply_issue_rules(data, out, retire_from=declared.graphs)
    _place_with_targets(declared, out)
    return out, report


# ---------------------------------------------------------------- evidence

def _cell(c):
    if isinstance(c, dict):
        return c.get('value', ''), c.get('type') == 'uri'
    return (str(c) if c is not None else ''), False


def _truthy(text):
    return str(text).strip().lower() in ('true', '1', 'yes')


def _bindings_of(declared):
    """Goal id -> {placeholder: item} from the data references the
    instantiation wrote."""
    bound = {}
    for idr in declared.idrs.values():
        ph = idr.get('placeholder')
        if not ph:
            continue
        for eid in idr['attached']:
            bound.setdefault(eid, {})[ph] = idr.get('item', '')
    return bound


def _same_item(item, want):
    """An item from the rows against an item from a data reference: the IRI,
    or the literal, or the local name when one side is a bare name."""
    item, want = str(item or ''), str(want or '')
    return bool(item) and (item == want or local_name(item) == local_name(want))


def _targets_of(declared, target: Target):
    """[(goal id, {placeholder: item})] for the goals whose data references
    carry every (placeholder, value) of the target's match -- by local name,
    literal or full IRI. A value of `*` takes every goal bound to the
    placeholder, whatever the value."""
    hits = []
    # A goal that challenges something (an issue the instantiation made)
    # carries the claim's data references too; it is an objection, and the
    # claim's evidence is not its own.
    objections = {ch for ch, _t in declared.challenges} | \
        {ch for ch, _k in getattr(declared, 'link_challenges', [])}
    for eid, items in _bindings_of(declared).items():
        el = declared.elements.get(eid)
        if not el or el['kind'] != 'goal' or eid in objections:
            continue
        if all(ph in items and (v == '*' or items[ph] == v or local_name(items[ph]) == v)
               for ph, v in target.match.items()):
            hits.append((eid, items))
    return sorted(hits, key=lambda h: natural_key(h[0]))


def _groups_of(hits, target: Target):
    """The matched goals grouped by their binding of the target's wildcard
    placeholders: one solution and one artefact per group. Without a
    wildcard there is one group, holding every matched goal, as before."""
    wild = [k for k, v in target.match.items() if v == '*']
    groups = {}
    for eid, items in hits:
        ident = tuple(items.get(k, '') for k in wild)
        if ident not in groups:
            groups[ident] = {
                'keys': {k: clean_key(local_name(items.get(k, '')) or '_') for k in wild},
                'binding': {k: items.get(k, '') for k in wild},
                'goals': [],
            }
        groups[ident]['goals'].append(eid)
    return [groups[k] for k in sorted(groups, key=lambda t: tuple(natural_key(x) for x in t))]


def _load_results(spec, report):
    """The results document of an evidence set or a summary: the SPARQL JSON
    per query, and when the run was (`report['ran']`). Absent means the
    queries have not run yet, which the report notes."""
    if not os.path.exists(spec.results_path):
        report['notes'].append('the mechanisms of %s have not run yet -- run `python hub.py '
                               'connect --fetch %s`' % (spec.name, spec.name))
        return {}
    try:
        with open(spec.results_path, encoding='utf-8') as fh:
            doc = json.load(fh)
    except (OSError, ValueError) as exc:
        raise ConnectError('%s: %s is not readable (%s)'
                           % (spec.name, os.path.basename(spec.results_path), exc))
    report['ran'] = str((doc or {}).get('ran') or '')
    return (doc or {}).get('mechanisms') or {}


def _load_parts(spec):
    """Target key -> the rows of the query that lists its parts, from the
    same results file."""
    try:
        with open(spec.results_path, encoding='utf-8') as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return {}
    return {k: ((v or {}).get('results') or {}).get('bindings') or []
            for k, v in ((doc or {}).get('parts') or {}).items()}


def _helpers(declared, results):
    """`iri(id)`: the IRI of a declared element, or one minted in the case's
    namespace; `rows_of(mechanism id)`: its result rows."""
    rdflib = _rdflib()
    NS = declared.ns

    def iri(nid):
        if nid in declared.iri_of:
            return rdflib.URIRef(declared.iri_of[nid])
        return rdflib.URIRef(iri_for(NS, nid))

    def rows_of(mid):
        r = results.get(mid) or {}
        return ((r.get('results') or {}).get('bindings') or []) if isinstance(r, dict) else []

    return iri, rows_of


def _emit_store(out, spec, iri):
    """The storage system: a gsnaug:System the artefacts are stored in."""
    rdflib = _rdflib()
    GA = rdflib.Namespace(GSNAUG)
    SCHEMA = rdflib.Namespace(config.SCHEMA)
    lit = rdflib.Literal
    store = iri(spec.storage['id'])
    out.add((store, rdflib.RDF.type, GA.System))
    out.add((store, SCHEMA.identifier, lit(spec.storage['id'])))
    out.add((store, rdflib.RDFS.label, lit(spec.storage['label'], lang='en')))
    if spec.storage['url']:
        out.add((store, SCHEMA.url, lit(spec.storage['url'])))
    return store


def _emit_mechanisms(spec, out, report, rows_of, iri):
    """Every mechanism of the spec as a gsnaug:Mechanism with its words, its
    query, what it ran against, when, and what it answered. Returns
    mechanism id -> IRI. Fills `report['mechanisms']`."""
    rdflib = _rdflib()
    GA = rdflib.Namespace(GSNAUG)
    HUB = rdflib.Namespace(config.HUB)
    SCHEMA = rdflib.Namespace(config.SCHEMA)
    PROVNS = rdflib.Namespace(PROV)
    DCT = rdflib.Namespace(DCTERMS)
    lit = rdflib.Literal
    mech_iri = {}
    for mid, m in spec.mechanisms.items():
        nid = 'M-%s-%s' % (spec.name, mid)
        s = iri(nid)
        mech_iri[mid] = s
        out.add((s, rdflib.RDF.type, GA[MECHANISM_CLASS]))
        # A mechanism that raises an issue is its agent; PROV calls a script a
        # software agent, and the shapes ask for prov:Agent outright. One a
        # person carries out (automated false) is an agent and no software.
        if m.automated is not False:
            out.add((s, rdflib.RDF.type, PROVNS.SoftwareAgent))
        out.add((s, rdflib.RDF.type, PROVNS.Agent))
        out.add((s, SCHEMA.identifier, lit(nid)))
        out.add((s, rdflib.RDFS.label, lit(m.label, lang='en')))
        if m.about:
            out.add((s, SCHEMA.description, lit(m.about, lang='en')))
        if m.automated is not None:
            out.add((s, GA.automated, lit(bool(m.automated))))
        for d in m.decides:
            out.add((s, GA.decides, lit(d)))
        if m.path:
            out.add((s, HUB.path, lit(m.path)))
        query = ''
        if m.query_path:
            query = spec.read(m.query_path, 'query of mechanism %s' % mid)
            out.add((s, HUB.query, lit(query)))
            out.add((s, HUB.queryFile, lit(spec.rel(m.query_path))))
        if m.program_path:
            query = spec.read(m.program_path, 'program of mechanism %s' % mid)
            out.add((s, HUB.program, lit(query)))
            out.add((s, HUB.programFile, lit(spec.rel(m.program_path))))
        # gsnaug:script is the text of what carries the mechanism out: the
        # query or the program, or the command that runs the script, or the
        # spec's own words.
        if m.script:
            out.add((s, GA.script, lit(m.script)))
        elif query:
            out.add((s, GA.script, lit(query)))
        elif m.path:
            out.add((s, GA.script, lit(m.path)))
        # What the mechanism needs in order to run -- an interpreter, a
        # package, a credential -- is a node the domain names, never a string.
        for term in m.requires:
            out.add((s, DCT.requires, rdflib.URIRef(term)))
        if spec.endpoint and runnable_of(m):
            out.add((s, HUB.endpoint, lit(spec.endpoint)))
        rows = rows_of(mid)
        runnable = runnable_of(m)
        ran_at = report['ran'] if (runnable and report['ran']) else m.executed
        mrep = {'kind': m.kind, 'label': m.label, 'rows': len(rows), 'ran': ran_at,
                'script': bool(m.path and not runnable)}
        if ran_at:
            out.add((s, HUB.ran, lit(ran_at)))
        if report['ran'] and runnable:
            out.add((s, HUB.rows, lit(len(rows))))
        if m.kind == 'check' and rows:
            t_ = sum(1 for r in rows if _truthy(_cell(r.get(m.outcome))[0]))
            f_ = len(rows) - t_
            mrep.update({'true': t_, 'false': f_})
            out.add((s, HUB.outcomeTrue, lit(t_)))
            out.add((s, HUB.outcomeFalse, lit(f_)))
        report['mechanisms'][mid] = mrep
    return mech_iri


def _rows_table(cols, rows, limit=200):
    """SPARQL JSON rows as the text table an artefact carries in
    `hub:snippet`, the same table an instantiation's selection carries."""
    from builder.instantiate import _table
    cells = [{c: (b[c].get('type'), b[c].get('value', '')) for c in cols if isinstance(b.get(c), dict)}
             for b in rows]
    return _table(cols, cells, limit=limit)


def _rows_table_json(cols, rows, limit=200):
    """The same rows as the structured table the viewer draws
    (`hub:snippetTable`)."""
    from builder.instantiate import _table_json
    cells = [{c: (b[c].get('type'), b[c].get('value', '')) for c in cols if isinstance(b.get(c), dict)}
             for b in rows]
    return _table_json(cols, cells, limit=limit)


def apply_evidence(declared, spec: EvidenceSpec):
    rdflib = _rdflib()
    _NS_CACHE[spec.path] = declared.ns
    _PREFIX_CACHE[spec.path] = getattr(declared, 'prefix', '') or 'case'
    NS = declared.ns
    GA = rdflib.Namespace(GSNAUG)
    GSN = rdflib.Namespace(config.GSN)
    HUB = rdflib.Namespace(config.HUB)
    SCHEMA = rdflib.Namespace(config.SCHEMA)
    PROVNS = rdflib.Namespace(PROV)
    DCT = rdflib.Namespace(DCTERMS)
    SH = rdflib.Namespace(SHACL)
    XSD = rdflib.XSD
    lit = rdflib.Literal
    out = rdflib.Graph()
    _bind(out, spec)
    report = {'name': spec.name, 'kind': 'evidence', 'about': spec.about,
              'spec': spec.rel(spec.path), 'results_file': spec.rel(spec.results_path),
              'fetched': os.path.exists(spec.results_path),
              'endpoint': bool(spec.endpoint),
              'ran': '', 'mechanisms': {}, 'targets': {}, 'issues': 0, 'challenges': 0,
              'reports': 0, 'failing': 0,
              'notes': [], 'slice': 'assurance/built/connection-%s.ttl' % spec.name}
    results = _load_results(spec, report)
    parts_rows = _load_parts(spec)
    iri, rows_of = _helpers(declared, results)
    # What a target takes back from the case: the link from an existing
    # solution to an existing artefact whose parts it now refers to.
    retract = []
    store = _emit_store(out, spec, iri)
    mech_iri = _emit_mechanisms(spec, out, report, rows_of, iri)

    def did(m):
        """Whether the did-form applies: a query that has results, or a
        script the spec says was executed."""
        return bool((report['ran'] and runnable_of(m)) or m.executed)

    # -- the targets: one solution and one artefact per claim, or per bound
    #    value when the match carries a wildcard --------------------------------
    for key, target in spec.targets.items():
        hits = _targets_of(declared, target)
        trep = {'goals': [g for g, _b in hits], 'items': 0, 'issues': 0, 'groups': 0,
                'reports': 0, 'failing': 0}
        report['targets'][key] = trep
        if not hits:
            report['notes'].append('%s: no claim carries %s -- nothing attached'
                                   % (key, ', '.join('%s=%s' % kv for kv in target.match.items())))
            continue
        groups = _groups_of(hits, target)
        trep['groups'] = len(groups)
        for group in groups:
            goals = group['goals']
            keys = group['keys']
            want = group['binding'].get(target.item_var) if target.item_var else None

            def rows_for(mid, want=want):
                m = spec.mechanisms[mid]
                rows = rows_of(mid)
                if want:
                    rows = [r for r in rows if _same_item(_cell(r.get(m.instance))[0], want)]
                return rows

            art_id = _fill_id(target.artefact['id'], keys)
            sol_id = _fill_id(target.solution['id'], keys)
            # An existing solution or artefact is one the case already has
            # (an instance of the template, say): the set adds its mechanisms
            # and parts to it, and makes nothing of its own.
            old_art = bool(target.artefact.get('existing'))
            old_sol = bool(target.solution.get('existing'))
            for what, eid, old in (('artefact', art_id, old_art), ('solution', sol_id, old_sol)):
                if old and eid not in declared.iri_of:
                    raise ConnectError('%s: target %s names the existing %s %s, which the '
                                       'case does not have' % (spec.name, key, what, eid))
            art = iri(art_id)
            sol = iri(sol_id)
            if not old_art:
                out.add((art, rdflib.RDF.type, GSN.Artefact))
                out.add((art, SCHEMA.identifier, lit(art_id)))
                out.add((art, rdflib.RDFS.label, lit(_fill_id(target.artefact.get('label') or art_id, keys), lang='en')))
                if target.artefact.get('desc'):
                    out.add((art, SCHEMA.description, lit(_fill_id(target.artefact['desc'], keys), lang='en')))
                out.add((art, GA.storedIn, store))
                out.add((art, HUB.connected, lit(spec.name)))
            # What a generation mechanism produced is the artefact itself:
            # its rows, kept as a table, as a summary keeps its result. The
            # rows are no parts, so the checks read the artefact whole. An
            # existing artefact (a list that a file holds) gets them too.
            for mid in target.generation:
                rows = rows_for(mid)
                if rows:
                    head = ((results.get(mid) or {}).get('head') or {}).get('vars') or list(rows[0])
                    out.add((art, HUB.snippet, lit(_rows_table(head, rows))))
                    out.add((art, HUB.snippetTable, lit(_rows_table_json(head, rows))))
            if target.generated_from:
                src = target.generated_from
                origin = iri(src) if src in declared.iri_of else rdflib.URIRef(spec.expand(src))
                out.add((art, GA.generatedFrom, origin))
            # What the artefact can be fetched, checked or produced with; and
            # what it was, for every mechanism that has run.
            for role in ('retrieval', 'check', 'generation'):
                can, done = MECHANISM_LINK[role]
                for mid in getattr(target, role):
                    out.add((art, GA[can], mech_iri[mid]))
                    if did(spec.mechanisms[mid]):
                        out.add((art, GA[done], mech_iri[mid]))
            # The items the retrieval mechanisms returned are the artefact's
            # parts -- for a wildcard target, the items of this one value.
            items, texts = {}, {}
            for mid in target.retrieval:
                m = spec.mechanisms[mid]
                for r in rows_for(mid):
                    value, is_iri = _cell(r.get(m.instance))
                    if not value:
                        continue
                    label, _l = _cell(r.get(m.label_var))
                    items.setdefault(value, (is_iri, label))
                    if m.text_var:
                        text, _t = _cell(r.get(m.text_var))
                        if text:
                            texts.setdefault(value, text)
            if target.parts:
                for r in parts_rows.get(key) or []:
                    value, is_iri = _cell(r.get(target.parts['instance']))
                    if not value or (want and not _same_item(value, want)):
                        continue
                    label, _l = _cell(r.get(target.parts['label_var']))
                    items.setdefault(value, (is_iri, label))
                    if target.parts['text_var']:
                        text, _t = _cell(r.get(target.parts['text_var']))
                        if text:
                            texts.setdefault(value, text)
            def item_node(value, is_iri):
                """The node an item is: itself when the rows gave an IRI,
                else one minted from the literal -- the same for the part
                the retrieval lists and the finding a check names."""
                if is_iri:
                    return rdflib.URIRef(value)
                return rdflib.URIRef(iri_for(NS, 'item-' + hashlib.md5(value.encode()).hexdigest()[:10]))

            # Each part is evidence in its own right: a gsn:Artefact with an
            # id, so the solution can refer to it (gsn:refersTo ranges over
            # artefacts) and the checks can be read item by item.
            part_nodes = []
            for value, (is_iri, label) in items.items():
                node = item_node(value, is_iri)
                out.add((node, rdflib.RDF.type, GA.ArtefactPart))
                out.add((node, rdflib.RDF.type, GSN.Artefact))
                pid = local_name(str(node))
                if pid in declared.iri_of and declared.iri_of[pid] != str(node):
                    pid = 'part-' + pid
                out.add((node, SCHEMA.identifier, lit(pid)))
                if label:
                    out.add((node, rdflib.RDFS.label, lit(label)))
                elif not is_iri:
                    out.add((node, rdflib.RDFS.label, lit(value)))
                if texts.get(value):
                    out.add((node, HUB.snippet, lit(texts[value])))
                out.add((node, GA.partOf, art))
                part_nodes.append(node)
            trep['items'] += len(items)
            out.add((art, HUB.items, lit(len(items))))
            part_of_value = {v: item_node(v, iri_) for v, (iri_, _l) in items.items()}
            if old_sol:
                # The existing solution keeps its words, its tags, its place
                # and what it referred to; it also refers to the parts, each
                # an artefact checked on its own (rule RL-AUG-part_inherits_checkable_with), so one part that
                # fails makes the solution not true (rule group truth_from_report). When the parts
                # are parts of the artefact it referred to, it refers to the
                # parts alone, as a solution the set makes does: the artefact
                # is known through them (gsnaug:partOf).
                for node in part_nodes:
                    out.add((sol, GSN.refersTo, node))
                if part_nodes and old_art:
                    retract.append((sol, GSN.refersTo, art))
                # "drops" names the artefacts the solution no longer refers
                # to: the parts stand in their place.
                for aid in target.solution.get('drops') or []:
                    if aid not in declared.iri_of:
                        raise ConnectError('%s: target %s drops the artefact %s, which the '
                                           'case does not have' % (spec.name, key, aid))
                    if part_nodes:
                        retract.append((sol, GSN.refersTo, iri(aid)))
                # "position" places the solution among its siblings.
                if target.solution.get('position') is not None:
                    out.add((sol, HUB.position, lit(int(target.solution['position']))))
            else:
                out.add((sol, rdflib.RDF.type, GSN.Solution))
                out.add((sol, SCHEMA.identifier, lit(sol_id)))
                out.add((sol, rdflib.RDFS.label, lit('Solution %s' % sol_id, lang='en')))
                statement = target.solution.get('statement') or target.artefact.get('label') or sol_id
                statement = _fill_id(statement.replace('{items}', str(len(items))), keys)
                out.add((sol, GSN.statement, lit(statement)))
                # The informal keywords the spec gives the solution
                # (gsnaug:tag), such as the test it is evidence for.
                tags = target.solution.get('tags') or target.solution.get('tag') or []
                for tag in ([tags] if isinstance(tags, str) else tags):
                    out.add((sol, GA.tag, lit(_fill_id(str(tag), keys))))
                # The solution refers to one artefact, or to its parts: each
                # part is an artefact in its own right, checked against the
                # graph by the mechanisms of the artefact it is part of (rule
                # RL-AUG-part_inherits_checkable_with), with a report of its own that rule group truth_from_report reads.
                if part_nodes:
                    for node in part_nodes:
                        out.add((sol, GSN.refersTo, node))
                else:
                    out.add((sol, GSN.refersTo, art))
                out.add((sol, GSN.uninstantiated, lit(False)))
                out.add((sol, HUB.connected, lit(spec.name)))
                for gid in goals:
                    out.add((iri(gid), GSN.supportedBy, sol))
            # Every FALSE a check mechanism answered is a revise issue
            # against the claim, naming the item and the mechanism that found
            # it. The issue is the ask; what the mechanism found as a whole is
            # the report below, which rule group truth_from_report reads.
            n_issues = 0
            unexamined = []
            for mid in target.check:
                m = spec.mechanisms[mid]
                rows = rows_for(mid)
                findings = []
                for r in rows:
                    outcome, _o = _cell(r.get(m.outcome))
                    if _truthy(outcome):
                        continue
                    value, is_iri = _cell(r.get(m.instance))
                    label, _l = _cell(r.get(m.label_var))
                    words = {k: _cell(v)[0] for k, v in r.items()}
                    words.update({'instance': local_name(value) if value else '?',
                                  'label': label or local_name(value) or '?'})
                    try:
                        text = m.issue.format(**words)
                    except (KeyError, IndexError, ValueError):
                        text = m.issue
                    findings.append((value, is_iri, text))
                    key_src = '%s|%s|%s' % (spec.name, mid, value or n_issues)
                    digest = hashlib.md5(key_src.encode()).hexdigest()[:8]
                    for gid in goals:
                        iid = 'I-%s-%s-%s' % (spec.name, mid, digest)
                        s = iri(iid)
                        out.add((s, rdflib.RDF.type, GA.Issue))
                        out.add((s, SCHEMA.identifier, lit(iid)))
                        out.add((s, GA.issueType, GA.revise))
                        out.add((s, GA.raisedAgainst, iri(gid)))
                        out.add((s, GA.raisedBy, mech_iri[mid]))
                        if spec.held_by:
                            out.add((s, GA.heldBy, rdflib.URIRef(spec.held_by)))
                        out.add((s, rdflib.RDFS.label, lit(text, lang='en')))
                        out.add((s, GSN.statement, lit(text)))
                        out.add((s, SCHEMA.description, lit(
                            '%s answered FALSE for this item of the evidence behind %s.'
                            % (m.label, gid), lang='en')))
                        if report['ran']:
                            out.add((s, DCT.created, lit(report['ran'])))
                        if value:
                            out.add((s, GA.linksTo, rdflib.URIRef(value) if is_iri else lit(value)))
                        n_issues += 1
                # The report: what this mechanism found over what the
                # solution refers to, in the form a SHACL engine writes. It
                # conforms when no item failed; each failed item is one
                # result. When the artefact has parts, each part the check
                # examined gets its own report, over the part; else one report
                # covers the artefact. The augmentation's rule group truth_from_report reads the
                # newest report per mechanism and target and sets the
                # solution's truth value from it. A mechanism that examined
                # nothing leaves no report: a run over no items proves nothing,
                # and the solution keeps no truth value.
                if not (report['ran'] and runnable_of(m)):
                    continue
                if not rows:
                    unexamined.append(mid)
                    continue
                if part_nodes:
                    per_part, stray = {}, []
                    for r in rows:
                        value, _i = _cell(r.get(m.instance))
                        hit = next((v for v in part_of_value if _same_item(value, v)), None)
                        if hit is None:
                            stray.append(value or '?')
                        else:
                            per_part.setdefault(hit, [])
                    for f in findings:
                        hit = next((v for v in part_of_value if _same_item(f[0], v)), None)
                        if hit is not None:
                            per_part.setdefault(hit, []).append(f)
                    reports = [(part_of_value[v], v, per_part[v]) for v in items if v in per_part]
                    if stray:
                        report['notes'].append(
                            '%s: %s examined %s, which the retrieval did not return as a part '
                            'of %s; no report is written for it'
                            % (key, mid, ', '.join(sorted(set(stray))), art_id))
                else:
                    reports = [(art, art_id, findings)]
                for target_node, ident, found in reports:
                    rid = 'R-%s-%s-%s' % (spec.name, mid, hashlib.md5(
                        ('%s|%s' % (ident if not part_nodes else '%s|%s' % (art_id, ident),
                                    report['ran'])).encode()).hexdigest()[:8])
                    rep = iri(rid)
                    out.add((rep, rdflib.RDF.type, SH.ValidationReport))
                    out.add((rep, SCHEMA.identifier, lit(rid)))
                    out.add((rep, SH.conforms, lit(not found)))
                    out.add((rep, PROVNS.wasGeneratedBy, mech_iri[mid]))
                    out.add((rep, PROVNS.used, target_node))
                    out.add((rep, PROVNS.generatedAtTime, lit(report['ran'], datatype=XSD.dateTime)))
                    out.add((rep, HUB.connected, lit(spec.name)))
                    for value, is_iri, text in found:
                        res = rdflib.BNode()
                        out.add((rep, SH.result, res))
                        out.add((res, rdflib.RDF.type, SH.ValidationResult))
                        if value:
                            out.add((res, SH.focusNode, item_node(value, is_iri)))
                        out.add((res, SH.resultSeverity, SH.Violation))
                        out.add((res, SH.resultMessage, lit(text, lang='en')))
                    trep['reports'] += 1
                    report['reports'] += 1
                    if found:
                        trep['failing'] += 1
                        report['failing'] += 1
            if unexamined:
                report['notes'].append(
                    '%s: %s examined no item of %s, so no report is written and the '
                    'solution %s carries no truth value'
                    % (key, ', '.join(unexamined), art_id, sol_id))
            trep['issues'] += n_issues
            report['issues'] += n_issues
    data = _union(declared)
    for t in retract:
        data.remove(t)
    report['challenges'] = apply_issue_rules(data, out, retire_from=declared.graphs)
    _place_with_targets(declared, out)
    report['retracted'] = len(retract)
    return out, report, retract


# ----------------------------------------------------------------- summaries

def _text(cell, keep_lines=False):
    """A result cell as words: the literal, or an IRI's local name. A
    percent-encoded name (`Ledgerline%20%28Core%29`, as a query that falls back
    to the IRI's local name returns it) is decoded. Lines are joined with
    ' / ' unless asked to keep them."""
    from urllib.parse import unquote
    v, is_iri = _cell(cell)
    v = local_name(v) if is_iri else str(v)
    if re.search(r'%[0-9A-Fa-f]{2}', v):
        v = unquote(v)
    parts = [ln.strip() for ln in v.replace('\r\n', '\n').split('\n') if ln.strip()]
    return '\n'.join(parts) if keep_lines else ' / '.join(parts)


def _clip(s, w):
    return s if len(s) <= w else s[:max(w - 1, 1)] + '…'


def _grid(header, data):
    """A plain-text table: header, rule, rows; cells padded, clipped at 48."""
    widths = [min(max([len(header[i])] + [len(row[i]) for row in data]), 48)
              for i in range(len(header))]
    lines = [' | '.join(_clip(header[i], widths[i]).ljust(widths[i]) for i in range(len(header))),
             '-+-'.join('-' * w for w in widths)]
    lines += [' | '.join(_clip(row[i], widths[i]).ljust(widths[i]) for i in range(len(header)))
              for row in data]
    return '\n'.join(ln.rstrip() for ln in lines)


def _tabular(summ: Summary, cols, rows):
    """The header, the shown rows as cell texts and how many rows were left
    out, of a summary laid out as a table or a matrix (rows by one column,
    columns by another, one column's value in the cells)."""
    if summ.layout == 'matrix':
        rk, ck, vk = summ.matrix['row'], summ.matrix['column'], summ.matrix['value']
        cells, rkeys, ckeys = {}, [], []
        for r in rows:
            rv, cv = _text(r.get(rk)), _text(r.get(ck))
            cells[(rv, cv)] = _text(r.get(vk))
            if rv not in rkeys:
                rkeys.append(rv)
            if cv not in ckeys:
                ckeys.append(cv)
        rkeys.sort(key=natural_key)
        ckeys.sort(key=natural_key)
        shown = rkeys[:summ.limit]
        return ([rk] + ckeys, [[rv] + [cells.get((rv, cv), '') for cv in ckeys] for rv in shown],
                len(rkeys) - len(shown))
    return (list(cols), [[_text(r.get(c)) for c in cols] for r in rows[:summ.limit]],
            max(0, len(rows) - summ.limit))


def _render_table(summ: Summary, cols, rows):
    """The structured table the viewer draws (`hub:snippetTable`), for a
    summary laid out as a table or a matrix; '' for a list, or no rows."""
    if not rows or summ.layout not in ('table', 'matrix'):
        return ''
    from builder.instantiate import table_json
    return table_json(*_tabular(summ, cols, rows))


def _render(summ: Summary, cols, rows):
    """The rows as the snippet the artefact carries: a table, a matrix
    (rows by one column, columns by another, one column's value in the
    cells) or a list (one block per row, the columns as lines)."""
    if not rows:
        return '(no rows)'
    if summ.layout == 'matrix':
        header, data, more = _tabular(summ, cols, rows)
        text = _grid(header, data)
        if more:
            text += '\n… %d more row(s)' % more
        return text
    if summ.layout == 'list':
        blocks = []
        for i, r in enumerate(rows[:summ.limit]):
            name = summ.row_names[i] if i < len(summ.row_names) else (
                'row %d' % (i + 1) if len(rows) > 1 else '')
            lines = [name] if name else []
            for c in cols:
                value = _text(r.get(c), keep_lines=True)
                if not value:
                    continue
                if len(cols) == 1:
                    lines += ['    ' + ln for ln in value.split('\n')]
                else:
                    first, *rest = value.split('\n')
                    lines.append('  %s: %s' % (c, first))
                    lines += ['    ' + ln for ln in rest]
            blocks.append('\n'.join(lines))
        text = '\n'.join(blocks)
        if len(rows) > summ.limit:
            text += '\n… %d more row(s)' % (len(rows) - summ.limit)
        return text
    data = [[_text(r.get(c)) for c in cols] for r in rows[:summ.limit]]
    text = _grid(list(cols), data)
    if len(rows) > summ.limit:
        text += '\n… %d more row(s)' % (len(rows) - summ.limit)
    return text


_WORDS = re.compile(r'\{([A-Za-z_][A-Za-z0-9_]*)(\+?)\}')


def _fill_words(template, words, rows=()):
    """`{column}` in a title or description becomes the first row's value;
    `{column+}` every distinct value of the column over the rows, in their
    order, joined by commas (the controls of a software: `IAM-01, IAM-02`)."""
    def one(m):
        if not m.group(2):
            return words.get(m.group(1), '')
        seen = []
        for r in rows:
            v = _text(r.get(m.group(1)))
            if v and v not in seen:
                seen.append(v)
        return ', '.join(seen)
    return re.sub(r'[ \t]+', ' ', _WORDS.sub(one, template)).strip()


def apply_summary(declared, spec: SummarySpec):
    """One artefact per context (or per value a template context's instances
    are bound to), holding the result of the summary's query as a table; the
    context refers to it, and the query is the mechanism it was generated
    with."""
    rdflib = _rdflib()
    _NS_CACHE[spec.path] = declared.ns
    _PREFIX_CACHE[spec.path] = getattr(declared, 'prefix', '') or 'case'
    GA = rdflib.Namespace(GSNAUG)
    GSN = rdflib.Namespace(config.GSN)
    HUB = rdflib.Namespace(config.HUB)
    SCHEMA = rdflib.Namespace(config.SCHEMA)
    lit = rdflib.Literal
    out = rdflib.Graph()
    _bind(out, spec)
    report = {'name': spec.name, 'kind': 'summary', 'about': spec.about,
              'spec': spec.rel(spec.path), 'results_file': spec.rel(spec.results_path),
              'fetched': os.path.exists(spec.results_path),
              'endpoint': bool(spec.endpoint),
              'ran': '', 'mechanisms': {}, 'summaries': {}, 'artefacts': 0, 'contexts': 0,
              'issues': 0, 'challenges': 0,
              'notes': [], 'slice': 'assurance/built/connection-%s.ttl' % spec.name}
    results = _load_results(spec, report)
    iri, rows_of = _helpers(declared, results)
    store = _emit_store(out, spec, iri)
    mech_iri = _emit_mechanisms(spec, out, report, rows_of, iri)
    bindings = _bindings_of(declared)

    for sid, summ in spec.summaries.items():
        rows = rows_of(sid)
        head = ((results.get(sid) or {}).get('head') or {}).get('vars') or \
            (list(rows[0].keys()) if rows else [])
        cols = summ.columns or [h for h in head if h != summ.by]
        srep = {'label': summ.label, 'rows': len(rows), 'artefacts': 0, 'contexts': 0}
        report['summaries'][sid] = srep
        # The artefacts: one per declared context, or one per value the
        # template context's instances are bound to, shared by those bound
        # to the same value.
        groups = {}
        if summ.by:
            for eid, el in declared.elements.items():
                if el['kind'] != 'context' or el.get('instantiates') not in summ.contexts:
                    continue
                value = (bindings.get(eid) or {}).get(summ.by)
                if not value:
                    continue
                art_id = _fill_id(summ.artefact, {summ.by: clean_key(local_name(value)) or '_'})
                groups.setdefault(art_id, {'value': value, 'contexts': []})['contexts'].append(eid)
            if not groups:
                report['notes'].append('%s: no instance of %s is bound to <%s> -- nothing attached'
                                       % (sid, ', '.join(summ.contexts), summ.by))
        else:
            for cid in summ.contexts:
                el = declared.elements.get(cid)
                if not el or el['kind'] != 'context':
                    report['notes'].append('%s: %s is not a context of the case -- nothing attached'
                                           % (sid, cid))
                    continue
                groups.setdefault(summ.artefact, {'value': None, 'contexts': []})['contexts'].append(cid)
        for art_id in sorted(groups, key=natural_key):
            grp = groups[art_id]
            sel = rows if grp['value'] is None else [
                r for r in rows if _same_item(_cell(r.get(summ.by))[0], grp['value'])]
            # A row with nothing in the shown columns is the key alone (a
            # product with no policy): the artefact exists, with no rows.
            shown = [r for r in sel if any(_text(r.get(c)) for c in cols)]
            first = sel[0] if sel else {}
            words = {k: (local_name(_cell(v)[0]) if _cell(v)[1] else _cell(v)[0]) for k, v in first.items()}
            if summ.by:
                words.setdefault(summ.by, local_name(grp['value']))
            label = (_fill_words(summ.title, words, sel) if summ.title else '') or summ.label
            desc = (_fill_words(summ.description, words, sel) if summ.description else summ.about)
            art = iri(art_id)
            out.add((art, rdflib.RDF.type, GSN.Artefact))
            out.add((art, SCHEMA.identifier, lit(art_id)))
            out.add((art, rdflib.RDFS.label, lit(label, lang='en')))
            if desc:
                out.add((art, SCHEMA.description, lit(desc)))
            out.add((art, GA.storedIn, store))
            out.add((art, GA.generableWith, mech_iri[sid]))
            if report['ran']:
                out.add((art, GA.generatedWith, mech_iri[sid]))
                # Layout `none`: the artefact is its title and description,
                # with no table.
                if summ.layout != 'none':
                    out.add((art, HUB.snippet, lit(_render(summ, cols, shown))))
                    table = _render_table(summ, cols, shown)
                    if table:
                        out.add((art, HUB.snippetTable, lit(table)))
            if summ.layout != 'none':
                out.add((art, HUB.items, lit(len(shown))))
            out.add((art, HUB.connected, lit(spec.name)))
            for cid in grp['contexts']:
                out.add((iri(cid), GSN.refersTo, art))
            srep['artefacts'] += 1
            srep['contexts'] += len(grp['contexts'])
            report['artefacts'] += 1
            report['contexts'] += len(grp['contexts'])
        if report['ran'] and not rows:
            report['notes'].append('%s: the query returned no row' % sid)
    return out, report


# ------------------------------------------------------------------ gather

class Connected(NamedTuple):
    path: str
    graph: object
    report: dict
    spec: object
    retract: tuple = ()     # triples of the case the connection takes back


def apply(declared, spec):
    """(graph, report, retracted triples) of one connection."""
    if isinstance(spec, EvidenceSpec):
        return apply_evidence(declared, spec)
    if isinstance(spec, SummarySpec):
        return apply_summary(declared, spec) + ([],)
    return apply_rule(declared, spec) + ([],)


def gather(connections_dir, declared):
    """Every connection applied to the declared case (which already holds the
    instances). Raises ConnectError."""
    out = []
    for spec in load_specs(connections_dir):
        g, report, retract = apply(declared, spec)
        out.append(Connected(spec.path, g, report, spec, tuple(retract)))
    return out


def serialize(connected: Connected):
    g = connected.graph
    r = connected.report
    body = g.serialize(format='turtle')
    header = (
        '# Connection %s (%s) -- GENERATED by tools/ac/connect.py from %s%s, %s.\n'
        '#\n'
        '# Do not edit: refresh the %s (python hub.py connect --fetch %s) and rebuild.\n'
        % (r['name'], r['kind'], r['spec'],
           (' and ' + r['facts_file']) if r['kind'] == 'rule' else (' and ' + r['results_file']),
           datetime.datetime.now().replace(microsecond=0).isoformat(),
           'facts' if r['kind'] == 'rule' else 'results', r['name']))
    for note in r['notes']:
        header += '# note: %s\n' % note
    return header + '\n' + body.rstrip() + '\n'


# --------------------------------------------------------------- fetching

def _http(endpoint, query, accept, timeout):
    import urllib.error
    import urllib.request
    req = urllib.request.Request(
        endpoint, data=query.encode('utf-8'), method='POST',
        headers={'Content-Type': 'application/sparql-query; charset=utf-8', 'Accept': accept})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            # One newline convention: a Windows text write would otherwise
            # turn the server's CRLF into CR CR LF, which Turtle cannot read.
            return resp.read().decode('utf-8').replace('\r\n', '\n').replace('\r', '\n')
    except urllib.error.HTTPError as exc:
        raise ConnectError('%s answered %d %s' % (endpoint, exc.code, exc.reason))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise ConnectError('could not reach %s (%s)' % (endpoint, getattr(exc, 'reason', exc)))


def fetch(spec, endpoint=None, timeout=120, times=None):
    """Run the connection's queries against the knowledge graph. Returns the
    text to write: Turtle facts for a rule, a JSON results document for an
    evidence set or a summary set. `times`, a dict, gets the milliseconds of
    each query and program, by mechanism id (the rule's fetch as "fetch", a
    target's parts as "parts:<key>"). They stay out of the results file, so
    that a fetch of the same graph writes the same file."""
    import time as _time
    times = {} if times is None else times

    def timed(key, t0):
        times[key] = round((_time.perf_counter() - t0) * 1000, 1)
    endpoint = endpoint or spec.endpoint
    if not endpoint:
        raise ConnectError('%s: no endpoint -- give --endpoint URL, or put '
                           '"endpoint" in %s' % (spec.name, os.path.basename(spec.path)))
    # A knowledge graph kept as a Turtle file (relative to the root) is
    # served for the queries; the results still name the file.
    from builder import kg_endpoint
    url = kg_endpoint.resolve(endpoint, os.path.dirname(os.path.dirname(spec.dir)))
    if isinstance(spec, RuleSpec):
        query = spec.substitute(spec.read(spec.fetch_path, 'fetch query'))
        t0 = _time.perf_counter()
        text = _http(url, query, 'text/turtle', timeout)
        timed('fetch', t0)
        _rdflib().Graph().parse(data=text, format='turtle')     # refuse what cannot be read
        return text
    ran = datetime.datetime.now().replace(microsecond=0).isoformat()
    doc = {'ran': ran, 'endpoint': endpoint, 'mechanisms': {}}
    for mid, m in spec.mechanisms.items():
        if m.program_path:
            t0 = _time.perf_counter()
            doc['mechanisms'][mid] = run_program(spec, m, os.path.dirname(os.path.dirname(spec.dir)),
                                                 timeout)
            timed(mid, t0)
            continue
        if not m.query_path:
            continue
        query = spec.substitute(spec.read(m.query_path, 'query of mechanism %s' % mid))
        t0 = _time.perf_counter()
        text = _http(url, query, 'application/sparql-results+json', timeout)
        timed(mid, t0)
        try:
            data = json.loads(text)
        except ValueError:
            raise ConnectError('%s: mechanism %s did not get SPARQL JSON results' % (spec.name, mid))
        if not isinstance(data, dict) or not isinstance(data.get('results'), dict):
            raise ConnectError('%s: mechanism %s did not get SPARQL JSON results' % (spec.name, mid))
        doc['mechanisms'][mid] = data
    # The queries that list a target's parts: no mechanisms, but run with them.
    for key, t in (getattr(spec, 'targets', None) or {}).items():
        if not t.parts:
            continue
        query = spec.substitute(spec.read(t.parts['query_path'], 'parts query of target %s' % key))
        t0 = _time.perf_counter()
        text = _http(url, query, 'application/sparql-results+json', timeout)
        timed('parts:' + key, t0)
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if not isinstance(data, dict) or not isinstance(data.get('results'), dict):
            raise ConnectError('%s: the parts query of target %s did not get SPARQL JSON '
                               'results' % (spec.name, key))
        doc.setdefault('parts', {})[key] = data
    return json.dumps(doc, ensure_ascii=False, indent=1) + '\n'


def write_fetched(spec, text):
    """The facts or results file, written whole. Returns a count: triples for
    a rule, result rows for an evidence set."""
    from app import hublib
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if isinstance(spec, RuleSpec):
        g = _rdflib().Graph()
        g.parse(data=text, format='turtle')
        hublib.write_atomic(spec.facts_path, text if text.endswith('\n') else text + '\n')
        return len(g)
    doc = json.loads(text)
    hublib.write_atomic(spec.results_path, text)
    return sum(len(((m or {}).get('results') or {}).get('bindings') or [])
               for m in (doc.get('mechanisms') or {}).values())
