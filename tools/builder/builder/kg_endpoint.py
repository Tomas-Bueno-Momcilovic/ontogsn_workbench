"""A SPARQL endpoint over one Turtle graph, on a free local port.

CONSTRUCT answers Turtle and SELECT answers SPARQL JSON, as GraphDB does,
so the fetch of the instantiation and of the connections runs unchanged
against it. The selftests serve their fixture graphs with it.

A spec's "endpoint" may also name a Turtle file, or a folder of them,
instead of a URL (the example's `"endpoint": "kg/ado"`, relative to its
root: one domain ontology, its TBox and its ABox). `resolve` serves such a
file, or the union of the folder's `.ttl` files, for the fetch, so the
spec, the mechanisms and the results all name the ontology, never a port.
`--kg` of tools/ac_instantiate.py and tools/ac_connect.py does the same
from the command line, for every spec at once.
"""

from __future__ import annotations

import os
import re
import threading

_served = {}


def resolve(endpoint, root=None):
    """The URL to send a query to: an http(s) URL as it is; a Turtle file
    or a folder of them (as given, or relative to `root`) served on a local
    port, once per file or folder while its files stay as they are. A long
    process sees a changed file: it is served again."""
    if not endpoint or re.match(r'^https?://', str(endpoint)):
        return endpoint
    for cand in [endpoint] + ([os.path.join(root, endpoint)] if root else []):
        files = turtle_files(cand)
        if files:
            key = os.path.abspath(cand)
            stamp = tuple((f, os.path.getmtime(f), os.path.getsize(f)) for f in files)
            old = _served.get(key)
            if old is None or old[2] != stamp:
                if old is not None:
                    old[0].shutdown()
                srv, url = serve(paths=files)
                _served[key] = (srv, url, stamp)
            return _served[key][1]
    return endpoint


def turtle_files(path):
    """The Turtle files a local endpoint names: the file itself, or every
    `.ttl` file in the folder, in name order. Empty when it names neither."""
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        return [os.path.join(path, n) for n in sorted(os.listdir(path)) if n.endswith('.ttl')]
    return []


def graph_of(path):
    """The graph a local endpoint answers from: the file, or the union of
    the folder's Turtle files."""
    import rdflib
    g = rdflib.Graph()
    for f in turtle_files(path):
        g.parse(f, format='turtle')
    return g


def serve(text=None, path=None, paths=None):
    """Serve the graph of `text` (Turtle), of the file at `path`, or of the
    union of the files in `paths`. Returns (server, endpoint URL);
    `server.shutdown()` stops it."""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import rdflib
    g = rdflib.Graph()
    if path is not None or paths:
        for f in ([path] if path is not None else []) + list(paths or []):
            g.parse(f, format='turtle')
    else:
        g.parse(data=text or '', format='turtle')

    class Endpoint(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode('utf-8')
            try:
                res = g.query(body)
                if res.type == 'CONSTRUCT':
                    data, ctype = res.serialize(format='turtle'), 'text/turtle'
                else:
                    data, ctype = res.serialize(format='json'), 'application/sparql-results+json'
                if isinstance(data, str):
                    data = data.encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', ctype)
                self.end_headers()
                self.wfile.write(data)
            except Exception as exc:                    # a bad query is the client's
                self.send_response(400)
                self.end_headers()
                self.wfile.write(str(exc).encode('utf-8'))

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(('127.0.0.1', 0), Endpoint)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, 'http://127.0.0.1:%d/sparql' % srv.server_address[1]
