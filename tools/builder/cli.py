#!/usr/bin/env python3
"""cli.py: the verbs of the builder that read or change the files of a case.

Each write makes sure of its input first and writes under one lock. The
build itself is `python tools/builder/ac_build.py --root PATH`, which writes
`assurance/built/` under the root.

    python tools/builder/cli.py --root PATH worklist [--kind KIND]
    python tools/builder/cli.py --root PATH instantiate [NAME] [--fetch [--endpoint URL]]
    python tools/builder/cli.py --root PATH connect [NAME] [--fetch [--endpoint URL]]
    python tools/builder/cli.py --root PATH audit run [--note "…"] [--by NAME]
    python tools/builder/cli.py --root PATH audit review MECHANISM ok|not-ok [--note "…"] [--by NAME]
    python tools/builder/cli.py --root PATH audit drop-run TIMESTAMP

`--root PATH` names the root of a case with the layout of the Assurance Case
Hub. For the public example, use `python tools/builder/example.py VERB`,
which joins the two parts of the example into one root.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    # A refusal goes to stderr with the same characters as the other text.
    sys.stderr.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hub_clone  # noqa: E402,F401  (the clone of the Hub, on the module path)

from builder import audits, case  # noqa: E402


def cmd_worklist(root: Path, args) -> int:
    att = case._load_attention(root)
    if not att:
        print("no assurance/built/attention.json under %s: build the case first: "
              "python tools/builder/ac_build.py --root PATH" % root)
        return 1
    items = att["items"]
    if args.kind:
        items = [i for i in items if i.get("kind") == args.kind]
    for it in items:
        print("%-17s %-24s %s"
              % (it["kind"], it.get("element", ""), it.get("detail", "")[:90]))
    print("%d item(s)" % len(items))
    return 0


def cmd_instantiate(root: Path, args) -> int:
    """The template instantiation: a report of what the rows expand to, or a
    refresh of the rows from the knowledge graph followed by a rebuild."""
    import ac_instantiate
    from builder import instantiate as _inst
    from builder import source as _source
    try:
        if not args.fetch:
            reps = ac_instantiate.report(str(root), args.names or None)
            if not reps:
                print("no instantiation specs under %s" % (root / "instantiation"))
                return 0
            for rep in reps:
                ac_instantiate._print_report(rep)
            return 0
        res = ac_instantiate.fetch(str(root), args.names or None, endpoint=args.endpoint,
                                   build=not args.no_build,
                                   what='references' if args.references else 'all')
    except _inst.InstantiationError as exc:
        print("instantiation refused: %s" % exc, file=sys.stderr)
        return 2
    except _source.SourceError as exc:
        print("case refused: %s" % exc, file=sys.stderr)
        return 2
    for name, n in res["fetched"].items():
        print("%s: %d row(s) written" % (name, n))
    for name, refs in res.get("references", {}).items():
        for aid, n in refs.items():
            print("%s: %s -> %d row(s) written" % (name, aid, n))
    if res["build"]:
        code, out, err = res["build"]
        sys.stdout.write(out)
        sys.stderr.write(err)
        return code
    return 0


def cmd_connect(root: Path, args) -> int:
    """The connections to the knowledge graph: a report of what the rules and
    evidence sets derived, or a refresh of their facts and results followed by
    a rebuild."""
    import ac_connect
    from builder import connect as _conn
    from builder import instantiate as _inst
    from builder import source as _source
    try:
        if not args.fetch:
            reps = ac_connect.report(str(root), args.names or None)
            if not reps:
                print("no connections under %s" % (root / "connections"))
                return 0
            for rep in reps:
                ac_connect._print_report(rep)
            return 0
        res = ac_connect.fetch(str(root), args.names or None, endpoint=args.endpoint,
                               build=not args.no_build)
    except _conn.ConnectError as exc:
        print("connection refused: %s" % exc, file=sys.stderr)
        return 2
    except (_source.SourceError, _inst.InstantiationError) as exc:
        print("case refused: %s" % exc, file=sys.stderr)
        return 2
    for name, n in res["fetched"].items():
        times = res.get("times", {}).get(name) or {}
        print("%s: %d fetched, %.0f ms" % (name, n, sum(times.values())))
        if args.times:
            for mid, ms in sorted(times.items(), key=lambda kv: -kv[1]):
                print("  %-40s %9.1f ms" % (mid, ms))
    if res["build"]:
        code, out, err = res["build"]
        sys.stdout.write(out)
        sys.stderr.write(err)
        return code
    return 0


def cmd_audit(root: Path, args) -> int:
    """The audit runs and the tester's reviews of the manual mechanisms
    (assurance/audits.json under the root)."""
    try:
        if args.action == "run":
            run = audits.record_audit(root, {}, by=args.by or "", note=args.note or "")
            print("audit run opened %s by %s" % (run["ts"], run["by"]))
        elif args.action == "drop-run":
            run = audits.drop_audit_run(root, args.ts)
            print("audit run dropped %s by %s, with %d review(s)"
                  % (run["ts"], run.get("by") or "?", len(run.get("reviews") or {})))
        else:
            rev = audits.set_audit_review(root, args.mechanism, args.verdict,
                                          note=args.note or "", by=args.by or "")
            print("%s: %s by %s at %s" % (args.mechanism, rev["verdict"], rev["by"], rev["ts"]))
    except (OSError, ValueError) as exc:
        print("audit refused: %s" % exc, file=sys.stderr)
        return 2
    print("it counts from the next build: python tools/builder/ac_build.py --root %s" % root)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="the verbs of the builder on the files of a case")
    ap.add_argument("--root", required=True, metavar="PATH",
                    help="the root of a case, before the verb")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("worklist", help="what in the case is waiting on a person")
    p.add_argument("--kind", help="only items of this kind")

    p = sub.add_parser("instantiate", help="the template instantiation (assurance/instantiation/): "
                                           "report what the rows expand to, or --fetch "
                                           "them from the knowledge graph and rebuild")
    p.add_argument("names", nargs="*", help="spec names (default: every spec)")
    p.add_argument("--fetch", action="store_true",
                   help="refresh the rows from the knowledge graph, then rebuild")
    p.add_argument("--endpoint", help="a SPARQL endpoint URL (default: the spec's)")
    p.add_argument("--no-build", action="store_true", help="fetch and stop")
    p.add_argument("--references", action="store_true",
                   help="with --fetch: only the results of the template's references to its "
                        "data (the spec's \"references\"), not the rows")

    p = sub.add_parser("connect", help="the connections to the knowledge graph "
                                       "(assurance/connections/): report what the rules and evidence "
                                       "sets derived, or --fetch their facts and results "
                                       "and rebuild")
    p.add_argument("names", nargs="*", help="connection names (default: every connection)")
    p.add_argument("--fetch", action="store_true",
                   help="refresh the facts, run the mechanisms, then rebuild")
    p.add_argument("--endpoint", help="a SPARQL endpoint URL (default: the connection's)")
    p.add_argument("--no-build", action="store_true", help="fetch and stop")
    p.add_argument("--times", action="store_true",
                   help="with --fetch: the time of each mechanism's query or program, in ms")

    p = sub.add_parser("audit", help="the audit runs and the tester's reviews of the manual "
                                     "mechanisms (assurance/audits.json)")
    au = p.add_subparsers(dest="action", required=True)
    q = au.add_parser("run", help="open a new audit run; the reviews of the previous one stay with it")
    q.add_argument("--note", help="what the run is for")
    q.add_argument("--by", help="who opened it (default: the hub)")
    q = au.add_parser("review", help="the tester's verdict on one manual mechanism, in the latest run")
    q.add_argument("mechanism", help="the mechanism id, e.g. M-manual-policy-read")
    q.add_argument("verdict", choices=("ok", "not-ok"))
    q.add_argument("--note", help="what was found; required on not-ok")
    q.add_argument("--by", help="who reviewed it (default: the tester)")
    q = au.add_parser("drop-run", help="remove one run and its reviews, for a run that a later run "
                                       "made out of date")
    q.add_argument("ts", help="the timestamp of the run, e.g. 2026-11-06T19:41:53")

    args = ap.parse_args()
    root = Path(args.root).resolve()
    return {"worklist": cmd_worklist, "instantiate": cmd_instantiate,
            "connect": cmd_connect, "audit": cmd_audit}[args.cmd](root, args)


if __name__ == "__main__":
    raise SystemExit(main())
