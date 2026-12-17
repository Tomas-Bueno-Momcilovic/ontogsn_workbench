"""What the latest audit says, read into the case.

The automated mechanisms write their own results (assurance/connections/*.results.json,
through the evidence sets). The manual ones answer through the tester, whose
reviews assurance/audits.json keeps. This module turns the latest run's reviews
into case triples, read as one more case file:

    reviewed OK      the artefact gsnaug:checkedWith the mechanism (the
                     did-form), with hub:ran the review's time, and a
                     conforming sh:ValidationReport over each artefact the
                     mechanism checks; rule group truth_from_report then makes the solution
                     that refers to the artefact true, when the
                     mechanism decides truth
    reviewed Not OK  a failing report over each artefact, with the tester's
                     note as its one result, so rule group truth_from_report makes the solution
                     not true; and a gsnaug:Issue of type revise, raised by
                     the tester against every claim that rests on such an
                     artefact; rule group revise_issue_challenges then makes it a challenge, and the
                     roll-up puts the claim in doubt

The report is the form the augmentation reads for what a check found
(prov:wasGeneratedBy the mechanism, prov:used the artefact, sh:conforms,
prov:generatedAtTime), written by hand here because a person ran the
mechanism and no engine wrote one.

A tester's review is a review, and the issue it raises is an ask the case
shows, not a verdict on the argument.
"""

from __future__ import annotations

import hashlib
from typing import NamedTuple

from ac import config
from builder import layout as paths

GSNAUG = 'https://w3id.org/OntoGSN/augmentation#'
PROV = 'http://www.w3.org/ns/prov#'
DCTERMS = 'http://purl.org/dc/terms/'
SHACL = 'http://www.w3.org/ns/shacl#'


class Audited(NamedTuple):
    path: str
    graph: object
    report: dict


def manual_mechanisms(declared):
    """The mechanisms a person carries out: gsnaug:automated false. Each with
    the artefacts it checks and the claims that rest on them."""
    out = []
    referred = {a for aids in declared.refers.values() for a in aids}
    for mid, m in sorted(declared.mechanisms.items()):
        if m.get('automated') is not False:
            continue
        # A part inherits the check of its artefact (rule RL-AUG-part_inherits_checkable_with); the tester
        # reviews the artefact, so it is listed alone.
        arts = [aid for aid, a in declared.artefacts.items()
                if not a.get('part_of')
                and any(e['id'] == mid for e in a.get('mechanisms') or [])]
        targets = [t for aid in arts for t in _reviewed(declared, aid, referred)]
        goals = sorted({g for g in _claims_on(declared, targets)})
        out.append({'id': mid, 'label': m.get('label') or mid, 'desc': m.get('desc', ''),
                    'kind': m.get('kind', ''), 'artefacts': arts, 'targets': targets,
                    'claims': goals})
    return out


def _reviewed(declared, aid, referred):
    """What a review of the artefact leaves a report over: each of its parts
    a solution refers to (a part is an artefact in its own right, and the
    solution refers to the parts alone), else the artefact itself."""
    parts = [p['id'] for p in declared.artefacts[aid].get('part_list') or []
             if p.get('id') in referred]
    return parts or [aid]


def manual_from_case(nodes):
    """The same listing as manual_mechanisms, read from the built case (the
    `nodes` of assurance/built/assurance-case.js) instead of the sources. It is
    for a reader that has the built case alone: the sources take the whole
    argument to parse, the case is one file. A manual mechanism attached to no
    artefact is not in the case and so not here; nothing could be reviewed
    against it anyway."""
    parents = {}
    for nid, n in nodes.items():
        for c in n.get('children') or []:
            parents.setdefault(c, []).append(nid)
    mechs, arts_of, claims_of = {}, {}, {}
    for nid, n in nodes.items():
        arts = list(n.get('artefacts') or [])
        for i in n.get('idrs') or []:
            arts += i.get('artefact_refs') or []
        # A part inherits its artefact's checks; the artefact is reviewed,
        # and the first part an element refers to carries its entry.
        arts = [w for a in arts for w in ((a.get('wholes') or []) if a.get('part_of') else [a])]
        for a in arts:
            for m in a.get('mechanisms') or []:
                if m.get('automated') is not False or not m.get('id') or not a.get('id'):
                    continue
                mid = m['id']
                mechs.setdefault(mid, m)
                arts_of.setdefault(mid, set()).add(a['id'])
                if n.get('kind') == 'goal':
                    claims_of.setdefault(mid, set()).add(nid)
                elif n.get('kind') == 'solution':
                    for p in parents.get(nid, []):
                        if (nodes.get(p) or {}).get('kind') == 'goal':
                            claims_of.setdefault(mid, set()).add(p)
    return [{'id': mid, 'label': m.get('label') or mid, 'desc': m.get('desc') or '',
             'kind': m.get('kind') or '', 'artefacts': sorted(arts_of.get(mid, ())),
             'claims': sorted(claims_of.get(mid, ()))}
            for mid, m in sorted(mechs.items())]


def _claims_on(declared, artefact_ids):
    """The goals that rest on the artefacts: a goal that refers to one, or
    whose solution does."""
    refers = {}
    for eid, aids in declared.refers.items():
        for aid in aids:
            refers.setdefault(aid, []).append(eid)
    parents = {}
    for p, c in declared.support:
        parents.setdefault(c, []).append(p)
    for aid in artefact_ids:
        for eid in refers.get(aid, []):
            el = declared.elements.get(eid) or {}
            if el.get('kind') == 'goal':
                yield eid
            elif el.get('kind') == 'solution':
                for p in parents.get(eid, []):
                    if (declared.elements.get(p) or {}).get('kind') == 'goal':
                        yield p


def gather(root, declared):
    """The latest run's reviews as a case graph, or None when there is none."""
    from builder import audits
    import rdflib
    run = audits.latest_audit(root)
    if not run or not run.get('reviews'):
        return None
    NS = declared.ns
    GA = rdflib.Namespace(GSNAUG)
    GSN = rdflib.Namespace(config.GSN)
    HUB = rdflib.Namespace(config.HUB)
    SCHEMA = rdflib.Namespace(config.SCHEMA)
    PROVNS = rdflib.Namespace(PROV)
    DCT = rdflib.Namespace(DCTERMS)
    SH = rdflib.Namespace(SHACL)
    lit = rdflib.Literal
    g = rdflib.Graph()
    g.bind('gsnaug', GA)
    g.bind('gsn', GSN)
    g.bind('hub', HUB)
    g.bind('schema', SCHEMA)
    g.bind('prov', PROVNS)
    g.bind('sh', SH)
    manual = {m['id']: m for m in manual_mechanisms(declared)}
    report = {'ts': run.get('ts', ''), 'ok': 0, 'not_ok': 0, 'issues': 0, 'reports': 0,
              'unknown': []}

    def iri(nid):
        if nid in declared.iri_of:
            return rdflib.URIRef(declared.iri_of[nid])
        return rdflib.URIRef(NS + nid.replace(':', '_').replace('.', '_'))

    testers = {}
    for mid, rev in sorted(run['reviews'].items()):
        m = manual.get(mid)
        if not m:
            report['unknown'].append(mid)
            continue
        who = str(rev.get('by') or 'the tester')
        tester = testers.get(who)
        if tester is None:
            tester = rdflib.URIRef(NS + 'Tester_' + hashlib.md5(who.encode()).hexdigest()[:8])
            g.add((tester, rdflib.RDF.type, PROVNS.Agent))
            g.add((tester, rdflib.RDF.type, PROVNS.Person))
            g.add((tester, rdflib.RDFS.label, lit(who)))
            testers[who] = tester
        mech = iri(mid)
        ts = str(rev.get('ts') or run.get('ts') or '')
        passed = rev.get('verdict') == 'ok'
        # The review as a report, one per artefact the mechanism checks, or
        # one per part of it that a solution refers to: the tester is the hand
        # that ran it. Rule group truth_from_report reads the newest report and sets the truth
        # value of the solution that refers to the artefact or the part.
        for aid in m['targets']:
            rid = 'R-audit-%s-%s' % (mid, hashlib.md5(('%s|%s' % (aid, ts)).encode()).hexdigest()[:8])
            rep = iri(rid)
            g.add((rep, rdflib.RDF.type, SH.ValidationReport))
            g.add((rep, SCHEMA.identifier, lit(rid)))
            g.add((rep, SH.conforms, lit(passed)))
            g.add((rep, PROVNS.wasGeneratedBy, mech))
            g.add((rep, PROVNS.used, iri(aid)))
            g.add((rep, PROVNS.wasAttributedTo, tester))
            if ts:
                g.add((rep, PROVNS.generatedAtTime, lit(ts, datatype=rdflib.XSD.dateTime)))
            if not passed:
                res = rdflib.BNode()
                g.add((rep, SH.result, res))
                g.add((res, rdflib.RDF.type, SH.ValidationResult))
                g.add((res, SH.focusNode, iri(aid)))
                g.add((res, SH.resultSeverity, SH.Violation))
                g.add((res, SH.resultMessage, lit(str(rev.get('note') or 'reviewed Not OK'), lang='en')))
            report['reports'] += 1
        if passed:
            report['ok'] += 1
            for aid in m['artefacts']:
                g.add((iri(aid), GA.checkedWith, mech))
            g.add((mech, HUB.ran, lit(ts)))
            g.add((mech, HUB.reviewedBy, lit(who)))
            continue
        report['not_ok'] += 1
        for gid in m['claims']:
            iid = 'I-audit-%s-%s' % (mid, hashlib.md5(gid.encode()).hexdigest()[:6])
            s = iri(iid)
            text = '%s found %s not in order: %s' % (who, m['label'], rev.get('note', ''))
            g.add((s, rdflib.RDF.type, GA.Issue))
            g.add((s, SCHEMA.identifier, lit(iid)))
            g.add((s, GA.issueType, GA.revise))
            g.add((s, GA.raisedAgainst, iri(gid)))
            g.add((s, GA.raisedBy, tester))
            g.add((s, rdflib.RDFS.label, lit(text, lang='en')))
            g.add((s, GSN.statement, lit(text)))
            g.add((s, SCHEMA.description, lit(
                'Raised by the audit of %s: the manual mechanism %s was reviewed Not OK.'
                % (run.get('ts', ''), mid), lang='en')))
            g.add((s, DCT.created, lit(rev.get('ts', run.get('ts', '')))))
            g.add((s, GA.linksTo, mech))
            report['issues'] += 1
    if not len(g):
        return None
    from builder.connect import apply_issue_rules, _place_with_targets, _union
    data = _union(declared)
    # The audit runs last, over the connections' slices too: a tester's
    # failing report retires the truth value an evidence set's conforming
    # one gave the solution, in that slice.
    apply_issue_rules(data, g, retire_from=declared.graphs)
    _place_with_targets(declared, g)
    return Audited(paths.at(paths.AUDITS, root), g, report)
