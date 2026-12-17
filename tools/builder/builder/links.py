"""assurance/built/links.json -- what the Links tab draws: one control claim's branch
of the case and the knowledge-graph items it is bound to, how those items
relate to each other, the evidence mechanisms behind its solutions, and the
issues raised against it.

Everything here is already in the build: the data references the
instantiation wrote, the `links` the specs declare between their variables
and mechanisms, the owners and issues the connections derived, the facts and
results they fetched. This module only arranges it per claim, so the tab
can draw a claim without a query. The claims it covers are the instance
goals bound to a hidden variable (the procedure behind a control); the one
named `default` is the example the tab opens with.
"""

from __future__ import annotations

import datetime
import json
import os

from builder import layout as paths
from builder.source import local_name, natural_key

write_atomic = None     # set lazily: hublib is on sys.path only under the build


def _write(path, text):
    global write_atomic
    if write_atomic is None:
        from app import hublib
        write_atomic = hublib.write_atomic
    write_atomic(path, text)


def _cell(c):
    if isinstance(c, dict):
        return c.get('value', '')
    return str(c) if c is not None else ''


def _names_from_rows(instantiated):
    """{variable: {item IRI or literal: name}} from any `<var>_name` column
    of the rows -- words for the Links tab that the instantiation itself
    does not use."""
    names = {}
    for inst in instantiated:
        spec = inst.instantiation.spec
        try:
            with open(spec.rows_path, encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        rows = (data.get('results') or {}).get('bindings', []) if isinstance(data, dict) else data
        for row in rows:
            for var in spec.variables:
                name = _cell(row.get(var + '_name'))
                raw = row.get(var)
                if not name or raw is None:
                    continue
                key = _cell(raw)
                v = spec.variables[var]
                if '://' not in key and not key.startswith('urn:') and v.get('namespace_iri') \
                        and not v.get('datatype_iri'):
                    key = v['namespace_iri'] + key
                names.setdefault(var, {})[key] = name
    return names


def _statements_about(declared, iris):
    """rdf:Statement individuals in the fetched facts whose rdf:subject is one
    of `iris`, with their literal properties and their object's label."""
    import rdflib
    out = {}
    RDF = rdflib.RDF
    for conn in getattr(declared, 'connected', []) or []:
        spec = conn.spec
        facts_path = getattr(spec, 'facts_path', None)
        if not facts_path or not os.path.exists(facts_path):
            continue
        g = rdflib.Graph()
        try:
            g.parse(facts_path, format='turtle')
        except Exception:
            continue
        for s in g.subjects(RDF.type, RDF.Statement):
            subj = g.value(s, RDF.subject)
            if subj is None or str(subj) not in iris:
                continue
            props = {}
            for p, o in g.predicate_objects(s):
                if isinstance(o, rdflib.Literal):
                    props[local_name(p)] = str(o)
            obj = g.value(s, RDF.object)
            entry = {
                'iri': str(s), 'subject': str(subj), 'props': props,
                'object': ({'iri': str(obj), 'label': str(g.value(obj, rdflib.RDFS.label) or '')
                            or local_name(obj)} if obj is not None else None),
                'source': conn.report['name'],
            }
            out.setdefault(str(subj), []).append(entry)
    return out


def _artefact_items(declared):
    """{artefact id: [{iri, label}]} -- the parts an evidence set listed."""
    import rdflib
    GA = rdflib.Namespace('https://w3id.org/OntoGSN/augmentation#')
    out = {}
    for conn in getattr(declared, 'connected', []) or []:
        g = conn.graph
        for item, art in g.subject_objects(GA.partOf):
            aid = declared.id_of.get(str(art))
            if not aid:
                continue
            label = g.value(item, rdflib.RDFS.label)
            out.setdefault(aid, []).append({'iri': str(item),
                                            'label': str(label) if label else local_name(item)})
    for aid in out:
        out[aid].sort(key=lambda x: natural_key(x['label']))
    return out


def write_links(c, declared, path, default=None, sibling_var=None):
    """Write assurance/built/links.json. Returns the document.

    `sibling_var` is the variable whose other values make a claim's sibling
    claims (the other audit categories of one control on one system); when
    the view spec does not name it, the variable with the fewest distinct
    values that still varies is taken. False means a claim has none."""
    instantiated = getattr(declared, 'instantiated', []) or []
    connected = getattr(declared, 'connected', []) or []
    names = _names_from_rows(instantiated)
    specs = [i.instantiation.spec for i in instantiated]
    # Hidden: a variable that rides with another or is collected by one --
    # a data item that never enters the words (the procedures of a control).
    hidden = {v for s in specs for v, d in s.variables.items()
              if d.get('with') or d.get('collect')}
    var_class = {}
    var_prop = {}
    for s in specs:
        for v, d in s.variables.items():
            if d.get('class'):
                var_class.setdefault(v, d['class'])
            if d.get('property'):
                var_prop.setdefault(v, d['property'])
    chain = [dict(link, spec=s.name) for s in specs for link in s.links]
    rule_links = [dict(link, spec=conn.spec.name) for conn in connected
                  if conn.report['kind'] == 'rule' for link in conn.spec.links]
    evidence_links = [dict(link, spec=conn.spec.name) for conn in connected
                      if conn.report['kind'] == 'evidence' for link in conn.spec.links]
    items_by_art = _artefact_items(declared)

    def ancestors(nid):
        out, seen = [], set()
        p = c.nodes[nid].get('parent')
        while p and p not in seen:
            seen.add(p)
            out.append(p)
            p = c.nodes[p].get('parent')
        return list(reversed(out))

    def display(var, idr):
        item = idr.get('item', '')
        name = (names.get(var) or {}).get(item)
        label = idr.get('label', '')
        words = label.split('=', 1)[1].strip() if '=' in label else label
        return words, name

    goals = {}
    procedures = set()
    for nid in c.order:
        n = c.nodes[nid]
        if n['kind'] != 'goal' or not n.get('instantiates'):
            continue
        # A collected variable gives one goal several data references (its
        # procedures): the first is the binding, and every item is kept.
        all_idrs = {}
        for i in n.get('idrs') or []:
            if i.get('placeholder'):
                all_idrs.setdefault(i['placeholder'], []).append(i)
        idrs = {var: lst[0] for var, lst in all_idrs.items()}
        if hidden and not (hidden & set(idrs)):
            continue
        branch = ancestors(nid) + [nid]
        binding = {}
        for var, idr in idrs.items():
            via = next((b for b in branch
                        if any(i.get('placeholder') == var for i in c.nodes[b].get('idrs') or [])),
                       nid)
            words, name = display(var, idr)
            binding[var] = {
                'item': idr.get('item', ''), 'literal': bool(idr.get('item_literal')),
                'label': words, 'name': name or '',
                'class': idr.get('item_class') or var_class.get(var, ''),
                'property': idr.get('item_property') or var_prop.get(var, ''),
                'via': via, 'hidden': var in hidden,
            }
            if len(all_idrs[var]) > 1:
                binding[var]['items'] = [i.get('item', '') for i in all_idrs[var]]
            if var in hidden:
                procedures.update(i['item'] for i in all_idrs[var] if i.get('item'))
        solutions = [k for k in n.get('children') or [] if c.nodes[k]['kind'] == 'solution']
        issues = [d for d in (n.get('defeaters') or []) if c.nodes[d].get('issue')]
        goals[nid] = {
            'branch': branch, 'binding': binding,
            'owners': list(n.get('owners') or []),
            'solutions': solutions,
            'issues': issues,
            'template': n.get('instantiates'),
            'siblings': {},
        }
    # Siblings: same template element, bindings equal except one variable.
    by_tpl = {}
    for gid, g_ in goals.items():
        by_tpl.setdefault(g_['template'], []).append(gid)
    for gid, g_ in goals.items():
        mine = {v: b['item'] for v, b in g_['binding'].items() if not b['hidden']}
        for other in by_tpl.get(g_['template'], []):
            if other == gid:
                continue
            theirs = {v: b['item'] for v, b in goals[other]['binding'].items() if not b['hidden']}
            diff = [v for v in mine if mine.get(v) != theirs.get(v)]
            if len(diff) == 1 and set(mine) == set(theirs):
                var = diff[0]
                g_['siblings'].setdefault(var, {})[goals[other]['binding'][var]['label']] = other
    # The sibling variable: named by the view, else the one with the fewest
    # distinct values that still has more than one. False: no siblings.
    if sibling_var is False:
        sibling_var = None
    elif not sibling_var or not any(sibling_var in g_['siblings'] for g_ in goals.values()):
        counts = {}
        for g_ in goals.values():
            for v, b in g_['binding'].items():
                if not b['hidden']:
                    counts.setdefault(v, set()).add(b['item'])
        varying = sorted((len(s), v) for v, s in counts.items() if len(s) > 1)
        sibling_var = varying[0][1] if varying else None
    for g_ in goals.values():
        g_['siblings'] = {sibling_var: g_['siblings'].get(sibling_var, {})} if sibling_var else {}
    statements = _statements_about(declared, procedures)
    for gid, g_ in goals.items():
        for var, b in g_['binding'].items():
            if not b['hidden']:
                continue
            for item in b.get('items') or [b['item']]:
                if item in statements:
                    g_.setdefault('statements', []).extend(statements[item])
    artefacts = {}
    for gid, g_ in goals.items():
        for sid in g_['solutions']:
            # A solution that refers to parts is drawn with the artefact they
            # are part of, which lists them as its items (the first part
            # carries its entry, as `wholes`).
            for a in [w for a in c.nodes[sid].get('artefacts') or []
                      for w in ((a.get('wholes') or []) if a.get('part_of') else [a])]:
                if a['id'] in artefacts:
                    continue
                entry = {k: v for k, v in a.items() if k != 'mechanisms'}
                entry['mechanisms'] = [{'role': m['role'], 'id': m['id']}
                                       for m in a.get('mechanisms') or []]
                entry['items'] = items_by_art.get(a['id'], [])[:200]
                artefacts[a['id']] = entry
    mechanisms = {mid: {k: v for k, v in m.items() if k != 'iri' and v not in ('', None)}
                  for mid, m in (declared.mechanisms or {}).items()}
    evidence = {conn.report['name']: {
        'about': conn.report.get('about', ''),
        'targets': conn.report.get('targets', {}),
        'storage': conn.spec.storage,
        'ran': conn.report.get('ran', ''),
    } for conn in connected if conn.report['kind'] == 'evidence'}
    if default is None or default not in goals:
        default = next(iter(sorted(goals, key=natural_key)), None) if goals else None
    doc = {
        'generated': datetime.datetime.now().replace(microsecond=0).isoformat(),
        'default': default,
        'sibling_var': sibling_var,
        'hidden': sorted(hidden),
        'chain': chain,
        'rule_links': rule_links,
        'evidence_links': evidence_links,
        'goals': goals,
        'artefacts': artefacts,
        'mechanisms': mechanisms,
        'evidence': evidence,
        'storage': dict(declared.storage or {}),
    }
    _write(path, json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    return doc


def view_spec(root):
    """`assurance/views/links.json`: the example the tab opens with (`default`) and the
    variable whose values make sibling claims (`siblings`). Absent means the
    first claim and the heuristic."""
    try:
        with open(paths.at(paths.VIEWS + '/links.json', root), encoding='utf-8') as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}
