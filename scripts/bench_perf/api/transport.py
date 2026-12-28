"""One HTTP/1.1 client and a loopback-only process. No external API calls."""

import http.client
import json
import marshal
import multiprocessing
import random
import socket
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from time import perf_counter_ns as now

from .measure import (
    canonical,
    check_rows,
    check_wire,
    load,
    reader,
    require,
    suffix,
    writer,
)

GETS = (
    "ibge-municipios-object",
    "ibge-municipios-30-0-page",
    "wine-quality-envelope",
    "online-retail-100-0-page",
)
POST = "beijing-pm25-post"


def variants(key):
    for codec in ["json", "tcf", "quick"] if key.endswith("-page") else ["json", "tcf"]:
        for compression in ("", "-gz"):
            yield codec + compression


def cases(root):
    manifest = json.loads((root / "inputs/manifest.json").read_bytes())
    items = {}
    for key in (*GETS, POST):
        obj, expected = load(root, key, manifest[key])
        for name in variants(key):
            raw = (
                root / "intermediates" / (f"{key}.{name}" + suffix(name))
            ).read_bytes()
            check_rows(expected, reader(name, raw))
            items[f"/{key}/{name}"] = (obj, expected, raw, name)
    return items


def media(name):
    return (
        "application/json" if name.startswith("json") else "text/plain; charset=utf-8"
    )


def serve(root, channel):
    items = cases(root)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        disable_nagle_algorithm = True

        def log_message(self, *args):
            pass

        def reply(self, status, name, body, ns):
            self.send_response(status)
            self.send_header("X-App-Ns", str(ns))
            if status == 200:
                self.send_header("Content-Type", media(name))
                if name.endswith("-gz"):
                    self.send_header("Content-Encoding", "gzip")
                self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if body:
                self.wfile.write(body)

        def do_GET(self):
            if self.path not in items:
                self.send_error(404)
                return
            rows, _, cached, name = items[self.path]
            ready = self.headers.get("X-Ready") == "1"
            start = now()
            data = cached if ready else writer(name, rows)
            self.reply(200, name, data, now() - start)

        def do_POST(self):
            if self.path not in items or not self.path.startswith("/" + POST + "/"):
                self.send_error(404)
                return
            _, expected, raw, name = items[self.path]
            if self.headers.get("Content-Length") != str(len(raw)):
                self.send_error(400)
                return
            body = self.rfile.read(len(raw))
            start = now()
            result = reader(name, body)
            self.reply(204, name, b"", now() - start)
            channel.send(canonical(result) == expected)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.timeout = 0.3
        channel.send(server.server_port)
        while not channel.poll():
            server.handle_request()


def exchange(conn, pipe, path, item, mode):
    rows, expected, wire, name = item
    client_ns = 0
    if mode == "post":
        headers = {"Content-Type": media(name)}
        if name.endswith("-gz"):
            headers["Content-Encoding"] = "gzip"
        start = now()
        raw = writer(name, rows)
        client_ns = now() - start
        conn.request("POST", path, body=raw, headers=headers)
    else:
        headers = {
            "X-Ready": "1" if mode == "ready" else "0",
            "Accept-Encoding": "gzip" if name.endswith("-gz") else "identity",
        }
        start = now()
        conn.request("GET", path, headers=headers)
    reply = conn.getresponse()
    body = reply.read()
    if mode != "post":
        decoding = now()
        result = reader(name, body)
        client_ns = now() - decoding
    total = now() - start
    server_ns = int(reply.getheader("X-App-Ns"))
    if mode == "post":
        require(reply.status == 204 and not body and pipe.poll(5) and pipe.recv(), path)
        check_wire(wire, raw)
    else:
        require(
            reply.status == 200 and reply.getheader("Content-Type") == media(name), path
        )
        require(
            (reply.getheader("Content-Encoding") == "gzip") == name.endswith("-gz"),
            path,
        )
        check_wire(wire, body)
        check_rows(expected, result)
    return [total, server_ns, client_ns]


def loopback(root):
    items = cases(root)
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe()
    proc = ctx.Process(target=serve, args=(root, child))
    proc.start()
    child.close()
    try:
        require(parent.poll(30), "server did not start")
        port = parent.recv()
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        try:
            conn.connect()
            conn.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock = conn.sock
            tasks = [
                (path, mode)
                for path in items
                for mode in (
                    ["post"]
                    if path.startswith("/" + POST + "/")
                    else ["ready", "dynamic"]
                )
            ]
            samples = {path + "/" + mode: [] for path, mode in tasks}
            rng = random.Random(856)
            for i in range(10):
                rng.shuffle(tasks)
                for path, mode in tasks:
                    times = exchange(conn, parent, path, items[path], mode)
                    require(conn.sock is sock, "HTTP connection changed")
                    if i:
                        samples[path + "/" + mode].append(times)
        finally:
            conn.close()
        parent.send("stop")
        proc.join(5)
        require(proc.exitcode == 0, "server failed")
    finally:
        if proc.is_alive():
            proc.terminate()
            proc.join()
        parent.close()
    (root / "outputs" / "http.json").write_bytes(canonical(samples))


# Use only the benchmark's own parent-to-child bytes, never user-provided marshal files.
COLD = r"""
import sys, time, marshal
rows=marshal.loads(sys.stdin.buffer.read())
start=time.perf_counter_ns()
if sys.argv[1]=="json":
    import json
    imported=time.perf_counter_ns()
    wire=json.dumps(rows,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
    back=json.loads(wire)
else:
    import tcf
    imported=time.perf_counter_ns()
    wire=tcf.encode(rows).encode()
    back=tcf.decode(wire.decode())
end=time.perf_counter_ns()
sys.stdout.buffer.write(marshal.dumps((imported-start,end-imported,wire,back)))
"""


def startup(root):
    items = cases(root)
    times = {}
    tasks = [f"/{key}/{codec}" for key in GETS[:2] for codec in ("tcf", "json")]
    rng = random.Random(986)
    for _ in range(7):
        rng.shuffle(tasks)
        for path in tasks:
            rows, expected, wire, name = items[path]
            data = marshal.dumps(rows)
            start = now()
            out = subprocess.check_output(
                [sys.executable, "-I", "-B", "-c", COLD, name], input=data, timeout=30
            )
            total = now() - start
            imported, codec, raw, back = marshal.loads(out)
            check_wire(wire, raw)
            check_rows(expected, back)
            times.setdefault(path, []).append([total, imported, codec])
    (root / "outputs" / "startup.json").write_bytes(canonical(times))
