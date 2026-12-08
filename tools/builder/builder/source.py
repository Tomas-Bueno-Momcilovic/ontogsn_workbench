#!/usr/bin/env python3
"""Reading the case: every OntoGSN ABox under assurance/argument/.

The case is written in OntoGSN, by hand, and that file IS the argument. This
module turns it into plain dicts the model can wire: the elements with their
kind and flags, the three kinds of edge (support, context, challenge), the
containment (case → modules → arguments → elements), the artefacts the
solutions refer to, the instantiation data references, the reified
relationships that carry a multiplicity ("1..N years") or an optionality, and
the augmentation (owners, issues, mechanisms, reports).

What it does NOT do is derive anything. Status, doubt, undeveloped-ness and
the defeater classification are the model's; this reads what the file says
and refuses what it cannot wire: an edge to an element nobody declared, two
elements claiming one id: because a case quietly built around a broken edge
would look complete.

Every `*.ttl` under `argument/` is an OntoGSN ABox file of the case. The case
may span several of them.
"""

from __future__ import annotations

import json
import os
import re
from ac import config

GSN, HUB, SCHEMA, TERMS, RDFS = (config.GSN, config.HUB, config.SCHEMA,
                                 config.TERMS, config.RDFS)
RDF_TYPE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#type'
RDF_SUBJECT = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#subject'
RDF_PREDICATE = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#predicate'
RDF_OBJECT = 'http://www.w3.org/1999/02/22-rdf-syntax-ns#object'

#: The element classes, by the builder's one-word kind. A `gsn:Defeater` typed
#: outright is honoured; the usual way a defeater arrives is as a goal or
#: solution that `gsn:challenges` something, which the model classifies.
KINDS = {
    'Goal': 'goal', 'Strategy': 'strategy', 'Solution': 'solution',
    'Context': 'context', 'Assumption': 'assumption',
    'Justification': 'justification', 'Module': 'module',
    'Defeater': 'defeater',
}

#: Flags read off an element as booleans, by their OntoGSN property.
FLAGS = ('top', 'away', 'public', 'uninstantiated', 'undeveloped', 'inDoubt',
         'defeated', 'contract', 'optional', 'multiple')


class SourceError(Exception):
    """A case file that cannot be read or cannot be wired. Always fatal to the
    build: nothing is written, the previous case stands."""


def _rdflib():
    try:
        import rdflib
    except ImportError:
        raise SourceError(
            'reading assurance/argument/*.ttl needs rdflib: pip install -r requirements.txt')
    return rdflib


def scan(argument_dir=None):
    """Parse every `*.ttl` under `argument_dir` once: [(path, graph)]."""
    argument_dir = argument_dir or config.ARGUMENT_DIR
    cases = []
    if not os.path.isdir(argument_dir):
        return cases
    rdflib = _rdflib()
    for name in sorted(os.listdir(argument_dir)):
        if not name.endswith('.ttl'):
            continue
        path = os.path.join(argument_dir, name)
        g = rdflib.Graph()
        try:
            g.parse(path, format='turtle')
        except Exception as exc:                 # rdflib raises a zoo of these
            raise SourceError('%s: not readable as Turtle (%s)' % (name, exc))
        cases.append((path, g))
    return cases


# ---------------------------------------------------------------- the reading

def _str(g, s, p, default=''):
    for o in g.objects(s, p):
        return str(o)
    return default


def _bool(g, s, p):
    """True/False when the file says so, None when it says nothing."""
    for o in g.objects(s, p):
        return str(o).strip().lower() in ('true', '1')
    return None


def _int(g, s, p):
    for o in g.objects(s, p):
        try:
            return int(str(o))
        except ValueError:
            return None
    return None


GSNAUG = 'https://w3id.org/OntoGSN/augmentation#'
DCTERMS = 'http://purl.org/dc/terms/'

#: The augmentation has one class of mechanism, gsnaug:Mechanism. The role
#: it plays for an artefact is the property that names it: what the artefact
#: can be fetched, checked or produced with, and what it was, once run.
#: The roles of an evidence mechanism, in the order every list of them is
#: given: what generated the artefact, what retrieved it, what checked it.
MECHANISM_KINDS = (
    ('generation', ('generableWith', 'generatedWith')),
    ('retrieval', ('retrievableWith', 'retrievedWith')),
    ('check', ('checkableWith', 'checkedWith')),
)
MECHANISM_ORDER = {role: i for i, (role, _props) in enumerate(MECHANISM_KINDS)}


def mechanism_sort_key(entry):
    """Generation, then retrieval, then check; by id within a role."""
    return (MECHANISM_ORDER.get(entry.get('role'), len(MECHANISM_ORDER)),
            natural_key(entry.get('id') or ''))


def _read_augmentation(rdflib, cases, d, typed, a):
    """The OntoGSN Augmentation (gsnaug:) in the case: who owns an element;
    the issues raised against elements and artefacts; the evidence
    mechanisms, storage systems, parts and provenance behind artefacts; the
    reports the checks left. Read across every case file, since a
    connection states these about elements another file declares."""
    G = rdflib.Namespace(GSNAUG)
    H = rdflib.Namespace(HUB)
    S = rdflib.Namespace(SCHEMA)
    PROV = rdflib.Namespace('http://www.w3.org/ns/prov#')
    SH = rdflib.Namespace('http://www.w3.org/ns/shacl#')
    DCT = rdflib.Namespace(DCTERMS)
    U = rdflib.URIRef

    def objects(s, p):
        """Every object of (s, p) across the case files, in file order."""
        out = []
        for _p, g in cases:
            for o in g.objects(s, p):
                if o not in out:
                    out.append(o)
        return out

    def first(s, p, default=''):
        for o in objects(s, p):
            return str(o)
        return default

    def label_of(iri):
        s = U(str(iri))
        return first(s, rdflib.RDFS.label) or first(s, S.name)

    def name(iri):
        return label_of(iri) or local_name(iri)

    def ref(iri):
        return {'iri': str(iri), 'label': name(iri)}

    def ident(iri):
        """The hub id of something, when the case gives it one."""
        return d.id_of.get(str(iri)) or first(U(str(iri)), S.identifier) or local_name(iri)

    aug_typed = {}
    for _path, g in cases:
        for s, o in g.subject_objects(a):
            if str(o).startswith(GSNAUG):
                aug_typed.setdefault(s, set()).add(local_name(o))
    # A mechanism's role is read off the artefacts that name it.
    roles_of = {}
    for _path, g in cases:
        for role, props in MECHANISM_KINDS:
            for prop in props:
                for _s, o in g.subject_objects(G[prop]):
                    roles = roles_of.setdefault(str(o), [])
                    if role not in roles:
                        roles.append(role)
    mech_of_iri = {}
    for path, g in cases:
        for s, classes in aug_typed.items():
            if (s, a, None) not in g:
                continue
            if 'Mechanism' in classes and str(s) not in mech_of_iri:
                kinds = [k for k, _p in MECHANISM_KINDS if k in roles_of.get(str(s), [])]
                mid = first(s, S.identifier).strip() or local_name(s)
                if mid in d.iri_of and d.iri_of[mid] != str(s):
                    raise SourceError('%s: the mechanism id %r is already taken by <%s>'
                                      % (os.path.basename(path), mid, d.iri_of[mid]))
                d.iri_of[mid] = str(s)
                d.id_of[str(s)] = mid
                mech_of_iri[str(s)] = mid
                d.mechanisms[mid] = {
                    'id': mid, 'iri': str(s), 'kind': kinds[0] if kinds else '',
                    'label': first(s, rdflib.RDFS.label).strip() or mid,
                    'desc': first(s, S.description).strip(),
                    'automated': _bool(g, s, G.automated),
                    # What its checks decide (gsnaug:decides): "truth" sets
                    # gsn:true by rule group truth_from_report, "validity" gsn:valid by rule group validity_from_report.
                    'decides': sorted(str(o) for o in objects(s, G.decides)),
                    'query': first(s, H.query),
                    'query_file': first(s, H.queryFile).strip(),
                    # A mechanism that is a Python program the fetch runs.
                    'program': first(s, H.program),
                    'program_file': first(s, H.programFile).strip(),
                    'path': first(s, H.path).strip(),
                    'endpoint': first(s, H.endpoint).strip(),
                    'ran': first(s, H.ran).strip(),
                    # The tester whose review ran a manual mechanism (the audit).
                    'reviewed_by': first(s, H.reviewedBy).strip(),
                    'rows': _int(g, s, H.rows),
                    'true': _int(g, s, H.outcomeTrue),
                    'false': _int(g, s, H.outcomeFalse),
                    # What it needs in order to run (dcterms:requires): nodes
                    # the domain names, an interpreter or a credential.
                    'requires': [ref(o) for o in objects(s, DCT.requires)],
                }
            if 'System' in classes:
                d.storage[str(s)] = {'iri': str(s),
                                     'label': first(s, rdflib.RDFS.label).strip() or local_name(s),
                                     'url': first(s, S.url).strip(),
                                     'desc': first(s, S.description).strip()}
            if 'Issue' in classes and str(s) not in d.issues:
                raised_by = first(s, G.raisedBy).strip()
                d.issues[str(s)] = {
                    'iri': str(s),
                    'type': local_name(first(s, G.issueType)) if first(s, G.issueType) else '',
                    'against': first(s, G.raisedAgainst).strip(),
                    'raised_by': raised_by,
                    'raised_by_label': (name(raised_by) if raised_by else ''),
                    'created': first(s, DCT.created).strip(),
                    'label': first(s, rdflib.RDFS.label).strip(),
                    'desc': first(s, S.description).strip(),
                    'outcome': first(s, G.issueOutcome).strip(),
                    # What the ask is about: a custom link, or (for an ask
                    # that is no GSN element) what it was derived from.
                    'links': [str(o) for o in objects(s, G.linksTo)]
                             + [str(o) for o in objects(s, PROV.wasDerivedFrom)
                                if o not in objects(s, G.linksTo)],
                }
    for iri, issue in d.issues.items():
        issue['id'] = ident(iri)
    # Owners, on any element, from any graph.
    for _path, g in cases:
        for s, o in g.subject_objects(G.ownedBy):
            eid = d.id_of.get(str(s))
            bucket = d.elements.get(eid) or d.artefacts.get(eid)
            if bucket is not None:
                owners = bucket.setdefault('owners', [])
                entry = ref(o)
                if entry not in owners:
                    owners.append(entry)
    # Issues onto the elements they are (after rule group revise_issue_challenges an issue is also a
    # goal) and the artefacts they target.
    for iri, issue in d.issues.items():
        eid = d.id_of.get(iri)
        if eid in d.elements:
            d.elements[eid]['issue'] = issue
        tid = d.id_of.get(issue['against'])
        if tid in d.artefacts:
            d.artefacts[tid].setdefault('issues', []).append(dict(issue))
    # Evidence provenance, on artefacts, from any graph.
    parts_of = {}
    for _path, g in cases:
        for role, props in MECHANISM_KINDS:
            for prop in props:
                for s, o in g.subject_objects(G[prop]):
                    aid = d.id_of.get(str(s))
                    if aid in d.artefacts:
                        entry = {'role': role, 'id': mech_of_iri.get(str(o)) or local_name(str(o))}
                        mechs = d.artefacts[aid].setdefault('mechanisms', [])
                        if entry not in mechs:
                            mechs.append(entry)
        for s, o in g.subject_objects(G.storedIn):
            aid = d.id_of.get(str(s))
            if aid in d.artefacts:
                d.artefacts[aid]['storage'] = d.storage.get(str(o)) or {
                    'label': name(o), 'url': ''}
        for part, o in g.subject_objects(G.partOf):
            aid = d.id_of.get(str(o))
            if aid in d.artefacts:
                bucket = parts_of.setdefault(aid, {})
                if str(part) not in bucket:
                    bucket[str(part)] = {'iri': str(part), 'label': name(part),
                                         'desc': first(part, S.description)}
        for s, o in g.subject_objects(G.generatedBy):
            aid = d.id_of.get(str(s))
            if aid in d.artefacts:
                d.artefacts[aid]['generated_by'] = name(o)
    for aid, parts in parts_of.items():
        d.artefacts[aid]['parts'] = len(parts)
        # The parts themselves, for the map: one dot each, in the column
        # before the artefact they are part of.
        d.artefacts[aid]['part_list'] = sorted(
            ({'id': d.id_of.get(p['iri']) or local_name(p['iri']), 'iri': p['iri'], 'label': p['label']}
             for p in parts.values()),
            key=lambda p: natural_key(p['label'] or p['id']))
        # A part that is an artefact itself (a solution refers to it) says
        # what it is part of, so the map draws it as a part.
        for piri in parts:
            pid = d.id_of.get(piri)
            if pid in d.artefacts:
                po = d.artefacts[pid].setdefault('part_of', [])
                if aid not in po:
                    po.append(aid)
    # The mechanisms a part inherits (rule RL-AUG-part_inherits_checkable_with) or carries itself, by part.
    for _path, g in cases:
        for role, props in MECHANISM_KINDS:
            for prop in props:
                for s, o in g.subject_objects(G[prop]):
                    if str(s) in d.id_of or 'ArtefactPart' not in aug_typed.get(s, set()):
                        continue
                    for aid, parts in parts_of.items():
                        if str(s) in parts:
                            mechs = parts[str(s)].setdefault('mechanisms', [])
                            entry = {'role': role, 'id': mech_of_iri.get(str(o)) or local_name(str(o))}
                            if entry not in mechs:
                                mechs.append(entry)
    # What each check found: the sh:ValidationReport a mechanism left
    # over an artefact or over a part of one, with the two PROV links rule group
    # truth_from_report reads. Read onto the artefact's entry for that mechanism, newest
    # first, so the viewer shows the verdict beside the mechanism and the
    # solution's truth value has its reason on the page.
    part_owner = {piri: aid for aid, parts in parts_of.items() for piri in parts}
    seen_reports = set()
    for _path, g in cases:
        for r in g.subjects(a, SH.ValidationReport):
            if str(r) in seen_reports:
                continue
            seen_reports.add(str(r))
            mech = first(r, PROV.wasGeneratedBy).strip()
            target = first(r, PROV.used).strip()
            if not mech or not target:
                continue                    # the rules ignore it too
            # A report over a part is the part's own (a part is an artefact in
            # its own right), and also listed with the mechanism on the
            # artefact it is part of, which the map draws once for all parts.
            aids = [x for x in (d.id_of.get(target), part_owner.get(target))
                    if x is not None and x in d.artefacts]
            if not aids:
                continue
            mid = mech_of_iri.get(mech) or local_name(mech)
            findings = []
            for res in objects(r, SH.result):
                focus = first(res, SH.focusNode)
                findings.append({'focus': focus,
                                 'focus_label': (name(focus) if focus else ''),
                                 'message': first(res, SH.resultMessage)})
            entry = {
                'iri': str(r),
                'id': first(r, S.identifier) or local_name(r),
                'conforms': _bool(g, r, SH.conforms),
                'time': first(r, PROV.generatedAtTime).strip(),
                'target': target,
                'target_label': name(target),
                'over_part': target in part_owner,
                # A struck report is kept as history; the rules skip it.
                'struck': bool(objects(r, PROV.invalidatedAtTime) or objects(r, PROV.wasInvalidatedBy)),
                'n_findings': len(findings),
                'findings': findings[:40],
                # Who ran it, for a manual mechanism: the tester the audit
                # attributes the report to (prov:wasAttributedTo).
                'by': (name(first(r, PROV.wasAttributedTo)) if first(r, PROV.wasAttributedTo) else ''),
            }
            for aid in dict.fromkeys(aids):
                mechs = d.artefacts[aid].setdefault('mechanisms', [])
                slot = next((m_ for m_ in mechs if m_['id'] == mid), None)
                if slot is None:
                    slot = {'role': 'check', 'id': mid}
                    mechs.append(slot)
                slot.setdefault('reports', []).append(dict(entry))
    for art in d.artefacts.values():
        for m_ in art.get('mechanisms') or []:
            if m_.get('reports'):
                m_['reports'].sort(key=lambda e: e['time'], reverse=True)
        if art.get('mechanisms'):
            art['mechanisms'].sort(key=mechanism_sort_key)
    for parts in parts_of.values():
        for part in parts.values():
            if part.get('mechanisms'):
                part['mechanisms'].sort(key=mechanism_sort_key)


def natural_key(text):
    """`RSC.2025.G1.1.Gatekeep.IAM10` after `RSC.2025.G1.1.Gatekeep.IAM9`,
    `G1.10` after `G1.9`: digits compare as numbers, everything else as
    text, case-insensitively."""
    return tuple(int(part) if part.isdigit() else part.lower()
                 for part in re.split(r'(\d+)', str(text)))


def local_name(iri):
    s = str(iri)
    for sep in ('#', '/'):
        if sep in s:
            s = s.rsplit(sep, 1)[1]
    return s


class Declared:
    """The case as the files declare it. Plain dicts, keyed by element id."""

    def __init__(self):
        self.paths = []          # the files read, in order
        self.graphs = []         # their rdflib graphs, same order
        self.ns = config.NS_DEFAULT
        # The prefix the case files bind to that namespace (`rsc` in the
        # example): what the slices write it as.
        self.prefix = 'case'
        self.case = None         # {id, label, statement, desc, ns, prefix, contains}
        self.elements = {}       # id -> element dict (see read_case)
        self.iri_of = {}         # id -> IRI string
        self.id_of = {}          # IRI string -> id
        self.support = []        # (parent id, child id) gsn:supportedBy
        self.context = []        # (owner id, context id) gsn:inContextOf
        self.challenges = []     # (challenger id, target id) gsn:challenges
        self.link_challenges = []  # (challenger id, relationship key) gsn:challenges
                                   # onto a reified gsn:Relationship
        self.relationship_iris = {}  # relationship IRI -> its key in `relationships`
        self.artefacts = {}      # id -> {id, label, desc, path, snippet, iri}
        self.refers = {}         # element id -> [artefact ids]
        self.idrs = {}           # id -> {id, label, artefacts, attached}
        self.relationships = {}  # (subject id, 'supportedBy'|..., object id) -> meta;
                                 # the object is a relationship's id when the
                                 # relationship challenges a relationship
        self.arguments = {}      # id -> {id, label, statement, ..., contains}
        self.modules = {}        # id -> {id, label, statement, contract, contains, supported_by}
        self.positions = {}      # id -> int, from hub:position
        self.notes = []          # what the reading had to say
        self.instantiated = []   # ac.instantiate.Instantiated, one per spec (set by inputs)
        self.instantiations = []  # their reports, for the glance
        self.connected = []      # ac.connect.Connected, one per connection (set by inputs)
        self.connections = []    # their reports, for the glance
        self.mechanisms = {}     # id -> evidence mechanism (gsnaug), see read_case
        self.storage = {}        # IRI -> {label, url} systems (gsnaug:System)
        self.issues = {}         # IRI -> issue (gsnaug), see read_case


def _snippet_of(s, g, cases, prop='snippet'):
    """An artefact's hub:snippet (or hub:snippetTable): from the slice that
    declares it, or from a later one -- a template's reference artefact is
    declared by the case file and filled by the instantiation that ran its
    query."""
    rdflib = _rdflib()
    snippet = _str(g, s, rdflib.URIRef(HUB + prop))
    for _later, g2 in cases:
        if g2 is not g:
            v = _str(g2, s, rdflib.URIRef(HUB + prop))
            if v:
                snippet = v
    return snippet


def _table_of(s, g, cases):
    """An artefact's hub:snippetTable, the tabular result the viewer draws
    as a table: {columns, rows, more}, or None."""
    text = _snippet_of(s, g, cases, 'snippetTable')
    if not text:
        return None
    try:
        t = json.loads(text)
    except ValueError:
        return None
    return t if isinstance(t, dict) and isinstance(t.get('columns'), list) else None


def read_case(cases) -> Declared:
    """Wire every ABox file into one `Declared`. Raises SourceError."""
    rdflib = _rdflib()
    d = Declared()
    if not cases:
        raise SourceError('no OntoGSN case under assurance/argument/: put the case '
                          'Turtle there (every *.ttl is read as part of the case)')
    a = rdflib.RDF.type
    typed = {}          # subject -> set of GSN class local names

    for path, g in cases:
        d.paths.append(path)
        d.graphs.append(g)
        for s, o in g.subject_objects(a):
            if str(o).startswith(GSN):
                typed.setdefault(s, set()).add(local_name(o))

    # The case namespace: the AssuranceCase's own, else the first element's.
    for path, g in cases:
        for s in typed:
            if 'AssuranceCase' in typed[s]:
                d.ns = str(s).rsplit('#', 1)[0] + '#' if '#' in str(s) \
                    else str(s).rsplit('/', 1)[0] + '/'
                break
    for path, g in cases:
        pfx = next((str(p) for p, n in g.namespaces() if str(n) == d.ns and str(p)), '')
        if pfx:
            d.prefix = pfx
            break

    def ident(g, s, what):
        nid = _str(g, s, rdflib.URIRef(SCHEMA + 'identifier')).strip()
        if not nid:
            nid = local_name(s)
            d.notes.append('%s <%s> carries no schema:identifier: using %r'
                           % (what, s, nid))
        if not config.TEMPLATE_ID_SHAPE.match(nid):
            raise SourceError('%s: %r is not a usable id: letters, digits, '
                              'dot, colon, dash and underscore only, starting '
                              'with a letter (a template id may also hold '
                              'placeholders, <a>.<cy>.G1.1)' % (what, nid))
        return nid

    def register(nid, s, what, path):
        if nid in d.iri_of and d.iri_of[nid] != str(s):
            raise SourceError('%s: two elements claim the id %r (<%s> and <%s>) '
                              ': ids are handles, and a handle names one thing'
                              % (os.path.basename(path), nid, d.iri_of[nid], s))
        d.iri_of[nid] = str(s)
        d.id_of[str(s)] = nid

    # ---- elements, artefacts, IDRs, arguments, modules, views, the case ----
    for path, g in cases:
        for s, classes in typed.items():
            if (s, a, None) not in g:
                continue                                # declared in another file
            kinds = [KINDS[c] for c in classes if c in KINDS]
            if len(set(kinds)) > 1:
                raise SourceError('%s: <%s> is typed as more than one kind (%s)'
                                  % (os.path.basename(path), s, ', '.join(sorted(classes))))
            if kinds:
                nid = ident(g, s, kinds[0])
                register(nid, s, kinds[0], path)
                el = {
                    'id': nid, 'kind': kinds[0], 'iri': str(s),
                    'statement': _str(g, s, rdflib.URIRef(GSN + 'statement')).strip(),
                    'label': _str(g, s, rdflib.URIRef(RDFS + 'label')).strip(),
                    'desc': _str(g, s, rdflib.URIRef(SCHEMA + 'description')).strip(),
                    'comment': _str(g, s, rdflib.URIRef(RDFS + 'comment')).strip(),
                    'refs': sorted(str(o) for o in
                                   g.objects(s, rdflib.URIRef(TERMS + 'references'))),
                    'source': os.path.basename(path),
                    # An instance made from a template element names it.
                    'instantiates': _str(g, s, rdflib.URIRef(HUB + 'instantiates')).strip(),
                    # Informal keywords (OntoGSN Augmentation, gsnaug:tag).
                    'tags': sorted({str(o) for _p2, g2 in cases
                                    for o in g2.objects(s, rdflib.URIRef(GSNAUG + 'tag'))}),
                }
                true = _bool(g, s, rdflib.URIRef(GSN + 'true'))
                # A truth value may be set in a later slice than the one that
                # declares the element: the augmentation's rule group truth_from_report, run over
                # the audit, sets a solution an evidence set declared. The
                # last slice read wins; the rules retire the older value, so
                # at most one is there.
                for _later, g2 in cases:
                    if g2 is not g:
                        v = _bool(g2, s, rdflib.URIRef(GSN + 'true'))
                        if v is not None:
                            true = v
                el['true'] = true
                for flag in FLAGS:
                    el[flag] = _bool(g, s, rdflib.URIRef(GSN + flag))
                pos = _int(g, s, rdflib.URIRef(HUB + 'position'))
                # A later slice may place an element among its siblings (a
                # connection, for a solution that an instantiation made).
                for _later, g2 in cases:
                    if pos is None and g2 is not g:
                        pos = _int(g2, s, rdflib.URIRef(HUB + 'position'))
                if pos is not None:
                    d.positions[nid] = pos
                if not el['statement']:
                    el['statement'] = el['label'] or nid
                    if kinds[0] != 'module':
                        d.notes.append('%s has no gsn:statement: its label '
                                       'stands in' % nid)
                d.elements[nid] = el
                continue
            if 'Artefact' in classes:
                aid = ident(g, s, 'artefact')
                register(aid, s, 'artefact', path)
                d.artefacts[aid] = {
                    'id': aid, 'iri': str(s),
                    'label': (_str(g, s, rdflib.URIRef(RDFS + 'label'))
                              or _str(g, s, rdflib.URIRef(GSN + 'statement'))
                              or aid).strip(),
                    'desc': _str(g, s, rdflib.URIRef(SCHEMA + 'description')).strip(),
                    'path': _str(g, s, rdflib.URIRef(HUB + 'path')).strip(),
                    'snippet': _snippet_of(s, g, cases),
                    'table': _table_of(s, g, cases),
                    'url': _str(g, s, rdflib.URIRef(SCHEMA + 'url')).strip(),
                    # An instantiated artefact names the data item it stands for,
                    # and where that item is kept when the rows said.
                    'item': _str(g, s, rdflib.URIRef(HUB + 'dataItem')).strip(),
                    'locations': sorted(str(o) for o in g.objects(s, rdflib.URIRef(HUB + 'location'))),
                    'instantiates': _str(g, s, rdflib.URIRef(HUB + 'instantiates')).strip(),
                    # When the item was made (dcterms:created).
                    'created': _str(g, s, rdflib.URIRef(DCTERMS + 'created')).strip(),
                    # The SHA-256 of its content (schema:sha256), when known:
                    # what a later change of the file is found by.
                    'sha256': _str(g, s, rdflib.URIRef(SCHEMA + 'sha256')).strip(),
                    # Where its parts come in a list of parts (hub:position):
                    # a regulation orders the items a context refers to.
                    'position': _int(g, s, rdflib.URIRef(HUB + 'position')),
                }
                continue
            if 'InstantiationDataReference' in classes:
                iid = ident(g, s, 'instantiation data reference')
                register(iid, s, 'instantiation data reference', path)
                item = next(iter(g.objects(s, rdflib.URIRef(HUB + 'dataItem'))), None)
                d.idrs[iid] = {
                    'id': iid, 'iri': str(s),
                    'label': _str(g, s, rdflib.URIRef(RDFS + 'label')).strip(),
                    'refers': [str(o) for o in g.objects(s, rdflib.URIRef(GSN + 'refersTo'))],
                    'attached': [str(o) for o in g.objects(s, rdflib.URIRef(GSN + 'attachedTo'))],
                    # What an instantiation wrote: the placeholder it binds, the
                    # knowledge-graph item (an IRI or a literal) and its class.
                    'placeholder': _str(g, s, rdflib.URIRef(HUB + 'placeholder')).strip(),
                    'item': str(item) if item is not None else '',
                    'item_is_iri': isinstance(item, rdflib.URIRef),
                    'item_class': _str(g, s, rdflib.URIRef(HUB + 'dataClass')).strip(),
                    'item_property': _str(g, s, rdflib.URIRef(HUB + 'dataProperty')).strip(),
                    'instantiates': _str(g, s, rdflib.URIRef(HUB + 'instantiates')).strip(),
                    # A selection's data reference: the variables whose values
                    # it lists (hub:selects).
                    'selects': sorted(str(o) for o in g.objects(s, rdflib.URIRef(HUB + 'selects'))),
                }
                continue
            if 'Argument' in classes:
                gid = ident(g, s, 'argument')
                register(gid, s, 'argument', path)
                d.arguments[gid] = {
                    'id': gid, 'iri': str(s),
                    'label': _str(g, s, rdflib.URIRef(RDFS + 'label')).strip(),
                    'statement': _str(g, s, rdflib.URIRef(GSN + 'statement')).strip(),
                    'desc': _str(g, s, rdflib.URIRef(SCHEMA + 'description')).strip(),
                    'intent': _str(g, s, rdflib.URIRef(GSN + 'intent')).strip(),
                    'applicability': _str(g, s, rdflib.URIRef(GSN + 'applicability')).strip(),
                    'type': _str(g, s, rdflib.URIRef(GSN + 'argumentType')).strip(),
                    'template': 'Template' in classes,
                    'structured': _bool(g, s, rdflib.URIRef(GSN + 'structured')),
                    'published': _bool(g, s, rdflib.URIRef(GSN + 'published')),
                    'final': _bool(g, s, rdflib.URIRef(GSN + 'final')),
                    'contains': [str(o) for o in g.objects(s, rdflib.URIRef(GSN + 'contains'))],
                    'instantiation_of': _str(g, s, rdflib.URIRef(GSN + 'instantiationOf')).strip(),
                }
                continue
            if 'AssuranceCase' in classes:
                cid = ident(g, s, 'assurance case')
                register(cid, s, 'assurance case', path)
                d.case = {
                    'id': cid, 'iri': str(s), 'ns': d.ns, 'prefix': d.prefix,
                    'label': _str(g, s, rdflib.URIRef(RDFS + 'label')).strip(),
                    'statement': _str(g, s, rdflib.URIRef(GSN + 'statement')).strip(),
                    'desc': _str(g, s, rdflib.URIRef(SCHEMA + 'description')).strip(),
                    'contains': [str(o) for o in g.objects(s, rdflib.URIRef(GSN + 'contains'))],
                }
                continue

    if not d.elements:
        raise SourceError('the case files declare no GSN elements')

    # An argument's membership may be stated in any case file: a connection
    # puts the solution or the issue it derives into the target's argument.
    for path, g in cases:
        for s, o in g.subject_objects(rdflib.URIRef(GSN + 'contains')):
            aid = d.id_of.get(str(s))
            if aid in d.arguments and str(o) not in d.arguments[aid]['contains']:
                d.arguments[aid]['contains'].append(str(o))

    # ---- the reified relationships ---------------------------------------
    # Read before the edges: OntoGSN lets a challenge target a relationship
    # (`gsn:challenges` ranges over `gsn:Relationship`), so a challenge's
    # object may be one of these rather than an element. A relationship whose
    # object is a relationship (a challenge to a challenge-able link) is keyed
    # by that relationship's id.
    reified = []
    for path, g in cases:
        for s in set(g.subjects(a, rdflib.URIRef(GSN + 'Relationship'))):
            rid = _str(g, s, rdflib.URIRef(SCHEMA + 'identifier')) or local_name(s)
            reified.append((path, g, s, rid))
    rel_id = {str(s): rid for _p, _g, s, rid in reified}
    for path, g, s, rid in reified:
        subj = d.id_of.get(_str(g, s, rdflib.URIRef(RDF_SUBJECT)))
        o = _str(g, s, rdflib.URIRef(RDF_OBJECT))
        obj = d.id_of.get(o) if d.id_of.get(o) in d.elements else rel_id.get(o)
        pred = local_name(_str(g, s, rdflib.URIRef(RDF_PREDICATE)))
        if subj is None or obj is None or not pred:
            d.notes.append('relationship <%s> names an element the case does '
                           'not declare: ignored' % s)
            continue
        meta = {
            'id': rid, 'iri': str(s),
            'type': _str(g, s, rdflib.URIRef(GSN + 'relationshipType')),
            'multiple': bool(_bool(g, s, rdflib.URIRef(GSN + 'multiple'))),
            'optional': bool(_bool(g, s, rdflib.URIRef(GSN + 'optional'))),
            'choice': bool(_bool(g, s, rdflib.URIRef(GSN + 'choice'))),
            'min': _int(g, s, rdflib.URIRef(GSN + 'minCardinality')),
            'max': _int(g, s, rdflib.URIRef(GSN + 'maxCardinality')),
            'comment': _str(g, s, rdflib.URIRef(RDFS + 'comment')).strip(),
        }
        d.relationships[(subj, pred, obj)] = meta
        d.relationship_iris[str(s)] = (subj, pred, obj)

    # ---- edges -----------------------------------------------------------
    def wire(pred, bucket, what):
        for path, g in cases:
            for s, o in g.subject_objects(rdflib.URIRef(GSN + pred)):
                sid, oid = d.id_of.get(str(s)), d.id_of.get(str(o))
                if sid is None or sid not in d.elements:
                    continue             # a module's or an argument's own edge, below
                if pred == 'challenges' and (oid is None or oid not in d.elements) \
                        and str(o) in d.relationship_iris:
                    link = (sid, d.relationship_iris[str(o)])
                    if link not in d.link_challenges:
                        d.link_challenges.append(link)
                        if link[1][1] == 'challenges':
                            d.notes.append('%s challenges the challenge %s: read, but a challenge '
                                           'to a challenge has no effect on status yet'
                                           % (sid, d.relationships[link[1]]['id']))
                    continue
                if oid is None or oid not in d.elements:
                    raise SourceError('%s: %s gsn:%s <%s>, which is not a declared '
                                      'element' % (os.path.basename(path), sid, pred, o))
                pair = (sid, oid)
                if pair not in bucket:
                    bucket.append(pair)

    wire('supportedBy', d.support, 'support')
    wire('inContextOf', d.context, 'context')
    wire('challenges', d.challenges, 'challenge')

    # Modules supporting modules (M-Root → M-RSC…) ride on the module itself.
    for mid, el in d.elements.items():
        if el['kind'] != 'module':
            continue
        s = rdflib.URIRef(el['iri'])
        d.modules[mid] = {
            'id': mid, 'label': el['label'], 'statement': el['statement'],
            'contract': el.get('contract'), 'iri': el['iri'],
            'contains': [], 'supported_by': [],
        }
        for path, g in cases:
            for o in g.objects(s, rdflib.URIRef(GSN + 'contains')):
                oid = d.id_of.get(str(o))
                if oid and oid in d.arguments and oid not in d.modules[mid]['contains']:
                    d.modules[mid]['contains'].append(oid)
            for o in g.objects(s, rdflib.URIRef(GSN + 'supportedBy')):
                oid = d.id_of.get(str(o))
                if oid and oid in d.elements and d.elements[oid]['kind'] == 'module':
                    d.modules[mid]['supported_by'].append(oid)
    # Module edges were collected as element support above; take them back out.
    d.support = [(p, c) for p, c in d.support
                 if d.elements[p]['kind'] != 'module']

    # ---- gsn:refersTo: solutions and contexts onto artefacts ---------------
    for path, g in cases:
        for s, o in g.subject_objects(rdflib.URIRef(GSN + 'refersTo')):
            sid = d.id_of.get(str(s))
            if sid is None or sid not in d.elements:
                continue
            aid = d.id_of.get(str(o))
            if aid is None or aid not in d.artefacts:
                raise SourceError('%s: %s gsn:refersTo <%s>, which is not a '
                                  'declared gsn:Artefact' % (os.path.basename(path), sid, o))
            d.refers.setdefault(sid, [])
            if aid not in d.refers[sid]:
                d.refers[sid].append(aid)
    for idr in d.idrs.values():
        idr['artefacts'] = [d.id_of[x] for x in idr.pop('refers')
                            if d.id_of.get(x) in d.artefacts]
        idr['attached'] = [d.id_of[x] for x in idr['attached']
                           if d.id_of.get(x) in d.elements]
    # ---- what instantiates what: IRIs to ids --------------------------------
    # A template outside the case (the audit pattern) is named by the id
    # the slice gives its IRI; the instance then says it instantiates a
    # pattern element, not an element of the case.
    def template_id(iri):
        if iri in d.id_of:
            return d.id_of[iri], False
        for _p, g in cases:
            v = g.value(rdflib.URIRef(iri), rdflib.URIRef(SCHEMA + 'identifier'))
            if v is not None:
                return str(v), True
        return local_name(iri), True

    for bucket in (d.elements, d.artefacts, d.idrs):
        for item in bucket.values():
            if item.get('instantiates'):
                item['instantiates'], item['instantiates_pattern'] =                     template_id(item['instantiates'])
    for arg in d.arguments.values():
        if arg.get('instantiation_of'):
            arg['instantiation_of'], _f = template_id(arg['instantiation_of'])

    # ---- the augmentation: owners, issues, evidence mechanisms --------------
    # These links may be stated in any case file about an element declared in
    # another (a connection derives them), so every graph is read for them.
    _read_augmentation(rdflib, cases, d, typed, a)

    return d


def multiplicity(meta):
    """`1..N`, `0..N`, `1..2`, `optional`: how the diagram labels an edge."""
    if not meta:
        return ''
    lo, hi = meta.get('min'), meta.get('max')
    if meta.get('multiple') or lo is not None or hi is not None:
        return '%s..%s' % ('0' if lo is None else lo, 'N' if hi is None else hi)
    if meta.get('optional'):
        return 'optional'
    return ''
