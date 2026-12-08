"""The case model: the Case node set, the build that wires it from the declared
case, and the roll-ups that resolve status and doubt."""

from __future__ import annotations

from builder.source import Declared, SourceError, natural_key


# ------------------------------------------------------------------ the roll-up

def roll_up_status(children):
    """A parent is as weak as its weakest developed child, and inherits its doubt.

    `children` is a list of (status, in_doubt) pairs. Children with no truth
    value (`na`, `none`) carry no weight either way: a parent over nothing
    but those is `na`: stated, nothing established under it.
    """
    real = [(s, d) for s, d in children if s not in ('na', 'none')]
    if not real:
        return ('na', False) if children else ('none', False)
    if any(s == 'notsat' for s, _ in real):
        return 'notsat', False
    return 'sat', any(d for _, d in real)


class Case:
    """The node set. Every node carries `id`, the handle that the file
    declares. `add` refuses a second element with the same id."""

    def __init__(self):
        self.nodes = {}
        self.order = []
        self.root = None

    def add(self, nid, kind, label, statement, parent=None, **kw):
        node = {
            'id': nid, 'kind': kind, 'label': label, 'statement': statement,
            'parent': parent, 'children': [], 'ctx': [], 'status': kw.pop('status', 'none'),
        }
        node.update(kw)
        if nid in self.nodes:
            raise ValueError('two elements claim the id %r' % nid)
        self.nodes[nid] = node
        self.order.append(nid)
        if parent:
            self.nodes[parent]['children'].append(nid)
        return node

    def ctx(self, nid, *ctx_ids):
        for cid in ctx_ids:
            if cid not in self.nodes[nid]['ctx']:
                self.nodes[nid]['ctx'].append(cid)


# --------------------------------------------------------------------- build

#: The order of the solutions of one claim by their test (gsnaug:tag): the
#: evidence of the design comes before the evidence of the effectiveness.
TEST_ORDER = ('Design & Implementation', 'Test of Effectiveness')


def sibling_key(d: Declared):
    """Siblings are ordered by their test where they are solutions with one
    (TEST_ORDER), then by `hub:position` where the file gives one, then by
    the natural order of their ids: deterministic, so two builds of one file
    draw the same map."""
    def key(nid):
        pos = d.positions.get(nid)
        el = d.elements.get(nid) or {}
        tests = [TEST_ORDER.index(t) for t in el.get('tags') or [] if t in TEST_ORDER]
        test = min(tests) if tests and el.get('kind') == 'solution' else len(TEST_ORDER)
        return (test, 0 if pos is not None else 1, pos or 0, natural_key(nid))
    return key


def build(declared: Declared, root=None):
    """Wire the declared case and resolve status. Returns the Case."""
    c = Case()
    d = declared
    key = sibling_key(d)

    # -- every declared element becomes a node ------------------------------
    for nid in sorted(d.elements, key=natural_key):
        el = d.elements[nid]
        if el['true'] is True:
            status = 'sat'
        elif el['true'] is False:
            status = 'notsat'
        else:
            status = 'none'
        c.add(nid, el['kind'], el['label'] or nid, el['statement'],
              status=status, desc=el['desc'] or '', comment=el['comment'] or '',
              refs=list(el['refs']), iri=el['iri'],
              top=bool(el['top']), away=bool(el['away']), public=bool(el['public']),
              uninstantiated=bool(el['uninstantiated']),
              explicit_undeveloped=el['undeveloped'],
              explicit_in_doubt=bool(el['inDoubt']),
              explicit_defeated=bool(el['defeated']),
              in_doubt=bool(el['inDoubt']), defeated=bool(el['defeated']),
              source=el['source'], instantiates=el.get('instantiates') or None,
              owners=list(el.get('owners') or []), issue=el.get('issue'))
        if el.get('instantiates_pattern'):
            c.nodes[nid]['instantiates_pattern'] = True
        if el.get('tags'):
            c.nodes[nid]['tags'] = list(el['tags'])

    # -- edges: support builds the tree, context hangs beside it -------------
    parents = {}
    for parent, child in d.support:
        if child in parents:
            # An element supported from two places is drawn once and linked
            # twice by the viewer; the tree keeps the first parent.
            c.nodes[parent]['children'].append(child)
            c.nodes[child].setdefault('also_under', []).append(parent)
            continue
        parents[child] = parent
        c.nodes[child]['parent'] = parent
        c.nodes[parent]['children'].append(child)
    for owner, ctx in d.context:
        c.ctx(owner, ctx)
    for nid in c.order:
        n = c.nodes[nid]
        n['children'].sort(key=key)
        n['ctx'].sort(key=key)

    # -- challenges: a defeater hangs off what it challenges; a challenger
    #    that is itself part of the argument is linked across the map -------
    supported = set(parents) | {cid for _o, cid in d.context}
    for challenger, target in d.challenges:
        n = c.nodes[challenger]
        n.setdefault('challenges', []).append(target)
        c.nodes[target].setdefault('challenged_by', []).append(challenger)
    for challenger, target in d.challenges:
        n = c.nodes[challenger]
        if challenger not in supported and n['kind'] != 'module':
            if n['kind'] != 'defeater':
                n['shape'] = n['kind']
                n['kind'] = 'defeater'
            if challenger not in c.nodes[target].setdefault('defeaters', []):
                c.nodes[target]['defeaters'].append(challenger)
    # A challenge may target a relationship: OntoGSN's `gsn:challenges` ranges
    # over `gsn:Relationship`. The link is named on its subject, by the key
    # rel_meta uses (`supportedBy:Sn1`). A challenger nothing supports is a
    # defeater, hung off the link's subject; the viewer draws its arrow onto
    # the link.
    for challenger, (subj, pred, obj) in d.link_challenges:
        n = c.nodes[challenger]
        link = {'id': d.relationships[(subj, pred, obj)]['id'], 'pred': pred, 'to': obj}
        n.setdefault('challenges_links', []).append(dict(link, **{'from': subj}))
        c.nodes[subj].setdefault('link_challenged_by', []).append(dict(link, by=challenger))
        if challenger not in supported and n['kind'] != 'module':
            if n['kind'] != 'defeater':
                n['shape'] = n['kind']
                n['kind'] = 'defeater'
            c.nodes[subj].setdefault('link_defeaters', []).append(dict(link, by=challenger))
    for nid in c.order:
        n = c.nodes[nid]
        for k in ('challenges', 'challenged_by', 'defeaters'):
            if n.get(k):
                n[k] = sorted(dict.fromkeys(n[k]), key=natural_key)
    # A defeater typed outright but challenging nothing is still a defeater;
    # it hangs off nothing, which the worklist will say.
    for nid in c.order:
        n = c.nodes[nid]
        if n['kind'] == 'defeater':
            n.setdefault('shape', 'goal')

    # -- containment: which argument and module each element belongs to ------
    arg_of, module_of = {}, {}
    for aid, arg in d.arguments.items():
        for iri in arg['contains']:
            eid = d.id_of.get(iri)
            if eid in c.nodes:
                arg_of[eid] = aid
    for mid, mod in d.modules.items():
        for aid in mod['contains']:
            module_of[aid] = mid
    for nid in c.order:
        n = c.nodes[nid]
        aid = arg_of.get(nid)
        if aid:
            n['argument'] = aid
            if module_of.get(aid):
                n['module'] = module_of[aid]
    for mid, mod in d.modules.items():
        n = c.nodes[mid]
        n['arguments'] = list(mod['contains'])
        n['module'] = mid

    # -- artefacts, instantiation data, relationship metadata ----------------
    def artefact_entry(a):
        """An artefact as the viewer takes it, with the evidence mechanisms
        behind it and what the build knows about each: kind, words, whether
        it ran and what it answered."""
        art = {k: v for k, v in d.artefacts[a].items() if v and k != 'iri'}
        art['mechanisms'] = [dict(e) for e in art.get('mechanisms') or []]
        for entry in art['mechanisms']:
            m = d.mechanisms.get(entry['id'])
            if m:
                entry.update({k: v for k, v in m.items()
                              if k not in ('id', 'iri') and v not in ('', None)})
        if not art['mechanisms']:
            del art['mechanisms']
        return art

    def whole_position(aid):
        """The hub:position of the artefact a part belongs to, or None."""
        ps = [d.artefacts[w].get('position') for w in d.artefacts[aid].get('part_of') or []
              if w in d.artefacts and d.artefacts[w].get('position') is not None]
        return min(ps) if ps else None

    for nid, aids in d.refers.items():
        # An element that refers to parts alone, each of an artefact with a
        # position (the regulation items of a context), lists them by that
        # position, then by label: BAIT, MaRisk, then DORA. The map stacks
        # them in this order. Any other list keeps the order of the files.
        if aids and all(whole_position(a) is not None for a in aids):
            aids = sorted(aids, key=lambda a: (whole_position(a),
                                               natural_key(d.artefacts[a].get('label') or a)))
        entries = [artefact_entry(a) for a in aids]
        # A solution that refers to parts does not refer to the artefact they
        # are part of; the viewer still draws that artefact's mechanisms (the
        # retrieval that returned the parts, the checks with every part's
        # report), once, off the first part. So the first part of each
        # artefact carries the artefact's entry.
        given = set()
        for e in entries:
            for w in e.get('part_of') or []:
                if w in d.artefacts and w not in given and w not in aids:
                    given.add(w)
                    e.setdefault('wholes', []).append(artefact_entry(w))
        c.nodes[nid]['artefacts'] = entries
    for idr in d.idrs.values():
        entry = {
            'id': idr['id'], 'label': idr['label'],
            'artefacts': [d.artefacts[a]['label'] for a in idr['artefacts']],
            'artefact_ids': list(idr['artefacts']),
        }
        # An instantiation's data reference: the placeholder, the item, its class.
        for key in ('placeholder', 'item', 'item_class', 'item_property', 'instantiates',
                    'selects'):
            if idr.get(key):
                entry[key] = idr[key]
        if idr.get('item') and not idr.get('item_is_iri'):
            entry['item_literal'] = True
        for eid in idr['attached']:
            e = dict(entry)
            # The template element carries the artefacts its references point
            # at in full -- the selection's table and the query behind it --
            # so the viewer can draw them; an instance names them by id.
            # So does an instance a spec hung a selection on: a data
            # reference with no placeholder that instantiates none of the
            # template's own (a pattern declares no selection to draw).
            if idr['artefacts'] and (c.nodes[eid].get('uninstantiated')
                                     or (c.nodes[eid].get('instantiates')
                                         and not idr.get('placeholder')
                                         and not idr.get('instantiates'))):
                e['artefact_refs'] = [artefact_entry(a) for a in idr['artefacts']]
            c.nodes[eid].setdefault('idrs', []).append(e)

    # -- instances of a template: what the instantiation made of each
    #    placeholder element, and the placeholders that hold instances --------
    for nid in c.order:
        n = c.nodes[nid]
        tid = n.get('instantiates')
        # An instance of a pattern element has no template in the case: an
        # element of the case that shares the id is another element.
        if not tid or tid not in c.nodes or n.get('instantiates_pattern'):
            continue
        c.nodes[tid].setdefault('instances', []).append(nid)
        # The trunk a template leaves standing: an uninstantiated element with
        # instances below it stays on the map when the placeholders are hidden.
        p = n.get('parent')
        while p and p in c.nodes:
            if c.nodes[p].get('uninstantiated'):
                c.nodes[p]['instance_ancestor'] = True
            p = c.nodes[p].get('parent')
    for nid in c.order:
        if c.nodes[nid].get('instances'):
            c.nodes[nid]['instances'].sort(key=natural_key)
    for (subj, pred, obj), meta in d.relationships.items():
        if subj in c.nodes:
            c.nodes[subj].setdefault('rel_meta', {})['%s:%s' % (pred, obj)] = {
                k: v for k, v in meta.items() if v not in ('', None, False) and k != 'iri'}

    # -- the root -----------------------------------------------------------
    c.root = root or find_root(c, d)

    # -- resolve -------------------------------------------------------------
    # Two passes. Truth values depend only on the file and the roll-up, so the
    # first pass settles them; which objections are cleared, and which elements
    # a true challenger puts in doubt, depend on those truth values, so they
    # are decided in between and the second pass carries the doubt up the tree.
    derive_undeveloped(c)
    for _pass in (1, 2):
        # Each pass starts from what the file says about doubt, so a doubt the
        # first pass raised before an objection was cleared does not stick.
        for nid in c.order:
            n = c.nodes[nid]
            n['in_doubt'] = bool(n.get('explicit_in_doubt'))
            n['defeated'] = bool(n.get('explicit_defeated'))
            n.pop('links_in_doubt', None)
        for nid in c.order:
            if not c.nodes[nid].get('parent') and c.nodes[nid]['kind'] != 'module':
                resolve_status(c, nid)
        if _pass == 1:
            clear_defeaters(c)
    # The roll-up never visits a context, nor a solution nothing supports
    # from above, so the rebuttal rule lands on them here: evidence a true
    # claim challenges is in doubt.
    for nid in c.order:
        if c.nodes[nid]['kind'] != 'module' and rebutted(c, nid):
            c.nodes[nid]['in_doubt'] = True
        if c.nodes[nid]['kind'] != 'module':
            link_doubt(c, nid)
    return c


def find_root(c, d):
    """The one goal the map hangs from: a top goal nothing supports. Where the
    case has several (one per module, say), the one whose module supports the
    others wins; failing that, the first by id, said out loud."""
    tops = [nid for nid in c.order
            if c.nodes[nid]['kind'] == 'goal' and not c.nodes[nid].get('parent')
            and c.nodes[nid].get('top')]
    if not tops:
        tops = [nid for nid in c.order
                if c.nodes[nid]['kind'] == 'goal' and not c.nodes[nid].get('parent')]
    if not tops:
        raise SourceError('the case has no goal without a parent: '
                          'nothing to hang the map from')
    if len(tops) > 1:
        supporting = {m for mod in d.modules.values() for m in mod['supported_by']}
        root_modules = set(d.modules) - supporting
        preferred = [t for t in tops if c.nodes[t].get('module') in root_modules]
        if len(preferred) == 1:
            return preferred[0]
        tops.sort(key=natural_key)
        print('note: %d top goals stand without a parent (%s): the map hangs '
              'from %s; the others are reached only if something supports them'
              % (len(tops), ', '.join(tops[:6]), tops[0]))
    return tops[0]


# ------------------------------------------------------------ status rules

def derive_undeveloped(c):
    """A goal or strategy nothing argues is undeveloped: GSN's hollow diamond.

    The file may say so itself (`gsn:undeveloped true`); where it says nothing,
    having no support under it is what decides. An undeveloped goal carries no
    truth value, so an explicit `gsn:true` on one is contradicted and dropped
    with a note.
    """
    for nid in c.order:
        n = c.nodes[nid]
        if n['kind'] not in ('goal', 'strategy'):
            continue
        flag = n.pop('explicit_undeveloped', None)
        has_support = bool(n['children'])
        undeveloped = (not has_support) if flag is None else flag
        if undeveloped:
            n['undeveloped'] = True
            if n['kind'] == 'goal':
                # A template placeholder may carry the author's truth value for
                # its instances to inherit; it holds nothing itself, and that
                # is not worth a note.
                if n['status'] != 'none' and not n.get('uninstantiated'):
                    print('note: %s is undeveloped and asserts a truth value: '
                          'the value is dropped; nothing under it establishes it' % nid)
                n['status'] = 'na'


def live_defeater(c, did):
    """A challenge that casts doubt today: instantiated, not cleared, and not
    itself judged false (an objection the file marks `gsn:true false` is a
    refuted one)."""
    dn = c.nodes.get(did) or {}
    return dn.get('kind') == 'defeater' and not dn.get('uninstantiated') \
        and not dn.get('cleared') and dn.get('status') != 'notsat'


def rebutted(c, nid):
    """The challengers of `nid` that the argument establishes: a claim with
    status `sat`, instantiated. OntoGSN's rule -- an element a true element
    challenges is in doubt -- in the model's terms."""
    # A cleared objection is one the argument has answered: the truth value
    # the Augmentation rules of the group revise_issue_challenges gave it (a revise issue is a true goal) no
    # longer counts against what it challenged.
    return [ch for ch in (c.nodes[nid].get('challenged_by') or [])
            if c.nodes.get(ch, {}).get('status') == 'sat'
            and not c.nodes[ch].get('uninstantiated')
            and not c.nodes[ch].get('cleared')]


def clear_defeaters(c):
    """A defeater is cleared when something the argument establishes rebuts it:
    a claim with status `sat` that challenges the defeater itself, or the
    evidence it stands on. The dialectic shape in words: "issue <n> has been
    addressed" challenges "<issue_id> comment", and once that claim is
    established the objection it answers stops propagating doubt.

    Nothing here changes what the file says about any element; it decides only
    whether the doubt still travels.
    """
    for nid in c.order:
        dn = c.nodes[nid]
        if dn['kind'] != 'defeater':
            continue
        cleared = list(rebutted(c, nid))
        for kid in dn['children']:
            cleared += rebutted(c, kid)
        cleared = list(dict.fromkeys(cleared))
        if cleared:
            dn['cleared'] = True
            dn['cleared_by'] = cleared
            # A cleared objection is a refuted one, and is written so: the
            # truth value the rules of the group revise_issue_challenges gave a revise issue would otherwise keep
            # saying a true goal challenges a claim nobody doubts.
            dn['status'] = 'notsat'


def resolve_status(c, nid, seen=None):
    """Post-order: a node's status is the roll-up of its developed children.

    Where the children carry no truth value at all, a truth value the FILE
    asserts on the node stands: an author may mark a claim established while
    the template beneath it is still a template.
    """
    seen = seen if seen is not None else set()
    node = c.nodes[nid]
    if nid in seen:
        return node['status'], node.get('in_doubt', False)
    seen.add(nid)
    if node['kind'] == 'solution':
        if rebutted(c, nid):
            node['in_doubt'] = True
        return node['status'], node.get('in_doubt', False)
    # Every child carries weight by the same rule: a goal or strategy by its
    # roll-up, a solution by its own truth value. OntoGSN's rules RL-GSN-solution_propagation_true and
    # RL-GSN-solution_propagation_false lift a solution's `gsn:true` to the goal it supports, and the
    # Augmentation rules of the group truth_from_report set that value, from the newest report
    # a check left over the artefact. A solution without one is
    # evidence cited, not evidence judged, and carries no weight either way.
    kids = list(node['children'])
    child = []
    for k in kids:
        child.append(resolve_status(c, k, seen))
    if node['kind'] in ('goal', 'strategy'):
        real = [(s, dd) for s, dd in child if s not in ('na', 'none')]
        node.pop('open_evidence', None)
        if real:
            node['status'], node['in_doubt'] = roll_up_status(child)
            # A claim rests on all its evidence: while a solution under it
            # carries no truth value, the claim is not satisfied, whatever
            # the others say (OntoGSN's TrueClaimSolutionShape). A false
            # one still makes it not satisfied.
            unjudged = [k for k, (s, _dd) in zip(kids, child)
                        if c.nodes[k]['kind'] == 'solution' and s == 'none']
            if node['kind'] == 'goal' and unjudged:
                node['open_evidence'] = unjudged
                if node['status'] == 'sat':
                    node['status'] = 'none'
        elif node['status'] in ('sat', 'notsat'):
            pass                                   # the file's own word stands
        elif child and all(s == 'na' for s, _ in child):
            node['status'] = 'na' if node['kind'] != 'strategy' else 'none'
        elif node['kind'] == 'strategy':
            node['status'] = 'none'
    # A live challenge casts doubt on what it challenges: including a claim
    # already judged false, where the open objection is a second, separate
    # reason not to rely on it. A solution-shaped one defeats it outright.
    for did in node.get('defeaters') or []:
        if live_defeater(c, did):
            node['in_doubt'] = True
            if c.nodes[did].get('shape') == 'solution':
                node['defeated'] = True
    # And an element a TRUE claim challenges is in doubt whatever the
    # challenger's kind -- the rebutted objection's evidence, say. OntoGSN's
    # own rule; the second pass is what lets it see the challenger's value.
    if rebutted(c, nid):
        node['in_doubt'] = True
    link_doubt(c, nid)
    return node['status'], node.get('in_doubt', False)


def link_doubt(c, nid):
    """A challenge to a link (rule RL-RSC-link_doubt, the hub's own; docs/FINDINGS.md
    compares it with RL-GSN-challenge_doubt, RL-GSN-support_doubt_propagation and
    RL-GSN-context_doubt_propagation of OntoGSN): while a live defeater, or a
    claim the argument establishes, challenges a supportedBy or inContextOf
    link of `nid`, that link is in doubt, and so is `nid`, which relies on
    what the link gives it. A parent is as weak as its weakest child, so
    doubting the parent is what doubting that one support amounts to. The
    links in doubt are listed on the node (`links_in_doubt`, by rel_meta's
    key) for the viewer and the TTL. A challenge to a `challenges` link has
    no effect yet."""
    node = c.nodes[nid]
    for x in node.get('link_challenged_by') or []:
        if x['pred'] not in ('supportedBy', 'inContextOf'):
            continue
        ch = c.nodes.get(x['by']) or {}
        standing = live_defeater(c, x['by']) or (
            ch.get('status') == 'sat' and not ch.get('uninstantiated') and not ch.get('cleared'))
        if standing:
            node['in_doubt'] = True
            key = '%s:%s' % (x['pred'], x['to'])
            if key not in node.setdefault('links_in_doubt', []):
                node['links_in_doubt'].append(key)

