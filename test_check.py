#!/usr/bin/env python3
"""Check that a failed probe's note says WHY it failed (stdlib only): python3 test_check.py

Eight short outages on 12-11..12-14 all logged `URLError` alone, so a DNS failure, a connect timeout and a
reset read the same (triotheo/platform#2872). The network cases go through the real probe(), against names and
addresses that never touch the site; the rest call reason() directly. Writes no file.
"""
from __future__ import annotations

import os
import socket
import ssl
import struct
import sys
import threading
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from http.client import InvalidURL

sys.dont_write_bytecode = True
import check  # noqa: E402

# one short try each, here only
check.PROBE_TRIES, check.PROBE_PAUSE, check.TIMEOUT = 1, 0, 2
# a proxy would answer in the network's place
for k in ("http_proxy", "HTTP_PROXY", "all_proxy", "ALL_PROXY"):
    os.environ.pop(k, None)

FAILED: list[str] = []


def expect(case: str, note: str, holds: bool) -> None:
    print(f"{'ok  ' if holds else 'FAIL'} {case:<16} {note}")
    if not holds:
        FAILED.append(case)


def listener() -> socket.socket:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    return s


def reset(s: socket.socket) -> None:
    """Take one request, then close with a RST instead of an answer."""
    c, _ = s.accept()
    c.recv(4096)
    c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    c.close()


def network() -> None:
    closed = listener()
    refused_port = closed.getsockname()[1]
    closed.close()
    silent, rude = listener(), listener()  # silent is never accepted: the kernel connects, nothing answers
    threading.Thread(target=reset, args=(rude,), daemon=True).start()
    cases = [
        ("dns", "http://status-test.invalid/", "gaierror: "),
        ("connect timeout", "http://10.255.255.1/", "TimeoutError: timed out"),
        ("refused", f"http://127.0.0.1:{refused_port}/", "ConnectionRefusedError: "),
        ("reset", f"http://127.0.0.1:{rude.getsockname()[1]}/", "ConnectionResetError: "),
        ("read timeout", f"http://127.0.0.1:{silent.getsockname()[1]}/", "TimeoutError: timed out"),
    ]
    with ThreadPoolExecutor(len(cases)) as pool:
        got = list(pool.map(lambda c: check.probe(c[1], {"status": 200}), cases))
    silent.close()
    rude.close()
    notes = {}
    for (case, _, kind), (ok, _, note) in zip(cases, got):
        notes[case] = note
        expect(case, note, not ok and note.startswith(f"no answer error: {kind}"))
    three = {notes[c] for c in ("dns", "connect timeout", "refused")}
    expect("distinct", f"{len(three)} of 3", len(three) == 3)


def units() -> None:
    # OpenSSL's real message shape: the cause sits after a fixed opening longer than the note
    for case, cause in (
        ("cert expired", "certificate has expired"),
        ("cert mismatch", "Hostname mismatch, certificate is not valid for 'example.org'."),
    ):
        full = f"[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: {cause} (_ssl.c:1015)"
        note = check.reason(urllib.error.URLError(ssl.SSLCertVerificationError(1, full)))
        expect(case, note, note.startswith(f"SSLCertVerificationError: {cause[:40]}"))

    note = check.reason(ssl.SSLZeroReturnError(6, "TLS/SSL connection has been closed (EOF)"))
    expect("slash kept", note, "TLS/SSL connection" in note)

    note = check.reason(urllib.error.URLError("no host given"))
    expect("string reason", note, note == "URLError: no host given")

    note = check.reason(TimeoutError())
    expect("no message", note, note == "TimeoutError")

    note = check.reason(ValueError("first line\n  second\tline\r\n"))
    expect("multi-line", note, note == "ValueError: first line second line")

    note = check.reason(ValueError("word " * 60))
    expect("over-long", note, len(note) <= 80 and note.endswith("…"))

    # nothing of the URL may survive: a full one, a bare host and path, and the path http.client echoes
    for case, e in (
        ("url", ValueError("unknown url type: 'htp://example.org/p?token=s3cret'")),
        ("bare host", ValueError("bad address example.org/p?token=s3cret")),
        ("echoed path", InvalidURL("URL can't contain control characters. '/p?token=a s3cret' (found at least ' ')")),
        ("url as reason", urllib.error.URLError("refused https://user:s3cret@example.org/p")),
    ):
        note = check.reason(e)
        expect(case, note, "URL" in note and not any(x in note for x in ("s3cret", "token", "example", "/")))

    class Mute(Exception):
        def __str__(self) -> str:
            raise RuntimeError

    note = check.reason(Mute())
    expect("str() raises", note, note == "Mute")


if __name__ == "__main__":
    network()
    units()
    print(f"{len(FAILED)} failed: {', '.join(FAILED)}" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)
