#!/usr/bin/env python3
"""Cut pen.js out of Back Office's script (deploy/gcp/ops-app/static/app.js): the calm pen's block and the
functions this page calls, their code verbatim. The source's comments stay behind: they are working notes,
and this repo is public. usage: extract_pen.py <platform root> <pen.js to write>
"""
import re, sys
from pathlib import Path

APP_JS = "deploy/gcp/ops-app/static/app.js"
HEADER = f"/* THE PEN: cut from {APP_JS} in the TrioTheo platform by extract_pen.py. Never edit by hand. */\n"
# a string or a regex literal (kept, group 1) or a comment (dropped): a "//" inside either is not a comment
TOKEN = re.compile(r"""("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|(?:(?<=[(=:,!&|?;{}])|(?<=\breturn))[ \t]*/(?![/*])(?:\\.|\[(?:\\.|[^\]\\\n])*\]|[^/\\\n\[])+/)|/\*.*?\*/|//[^\n]*""", re.S)


class Missing(Exception):
    """something the build cuts on is gone from the platform: it stops and says what"""


def read(repo: Path, rel: str) -> bytes:
    try:
        return (Path(repo) / rel).read_bytes()
    except OSError as e:
        raise Missing(f"the file {rel}") from e


def strip_comments(code: str) -> str:
    def keep(m):
        if m.group(0).startswith("/*!"):
            raise Missing(f"a way to carry the licence notice now in the pen's code, {APP_JS}")
        return m.group(1) or " "
    out = TOKEN.sub(keep, code)
    if "`" in out:   # TOKEN does not read template literals: stop, rather than write a broken pen.js
        raise Missing(f"a way to read the template literal now in the pen's code, {APP_JS}")
    return "".join(line + "\n" for line in (l.rstrip() for l in out.split("\n")) if line)


def find(pattern: str, src: str, name: str, rel: str = APP_JS) -> re.Match:
    m = re.search(pattern, src, re.M | re.S)
    if not m:
        raise Missing(f"{name} in {rel}")
    return m


def extract(repo: Path) -> str:
    src = read(repo, APP_JS).decode("utf-8")

    def line(start):
        return find(rf"^{re.escape(start)}[^\n]*$", src, f"the line '{start}'").group(0)

    def fn(name):
        """one top-level function: its one line, or through its closing brace at column 0"""
        first = line(f"function {name}(")
        if first.endswith("}") and first.count("{") == first.count("}"):
            return first
        return find(rf"^function {name}\(.*?^\}}$", src, f"the end of function {name}").group(0)

    start, end = "/* ── THE CALM PEN", "/* ── end of the calm pen ── */"
    find(rf"^{re.escape(start)}", src, f"the marker '{start}'")
    pen = find(rf"^{re.escape(start)}.*?{re.escape(end)}", src, f"the marker '{end}'").group(0)
    parts = [fn("mulberry"), pen, fn("jitterCircle"),
             # Back Office draws with DOM nodes, so its sketch and coinFace bring their helpers
             line("var SVG_NS = "), fn("setAttrs"), fn("S"), fn("put"), fn("svgBox"), fn("mix"),
             fn("once"), line("var INKS = "), fn("sketch"), fn("coinFace")]
    return HEADER + "".join(strip_comments(p) for p in parts)


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: extract_pen.py <platform root> <pen.js to write>", file=sys.stderr)
        return 2
    try:
        out = extract(Path(sys.argv[1]))
    except Missing as e:
        print(f"extract_pen stopped, missing: {e}", file=sys.stderr)
        return 1
    Path(sys.argv[2]).write_text(out, encoding="utf-8")
    print(len(out.encode()), "bytes;", ", ".join(re.findall(r"^function (\w+)", out, re.M)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
