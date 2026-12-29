#!/usr/bin/env python3
"""Are the committed pen.js and index.html what today's platform source produces? Stdlib only, run by hand
(the platform repo is private and this one is public, so no workflow runs it). It builds in memory and never
writes here.

  python3 check_look.py <triotheo platform root>               exit 0 current, 1 old (and it names what is old)
  python3 check_look.py <triotheo platform root> --self-test   plants faults on temp copies; each must be named
A second path, the folder holding pen.js and index.html, defaults to this one.
"""
import os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode = True   # before the imports: a check leaves no __pycache__ behind
from extract_pen import APP_JS, Missing, extract
from build_page import APP_CSS, FAV_SVG, MARK, SOURCES, build

HERE = Path(__file__).resolve().parent
# the parts of index.html a rebuild can be named by; what differs outside them is "the page"
PARTS = {
    "the pen": r'<script id="pen">.*?</script>',
    "the mark": r'<span class="mark".*?</span>',
    "the tab icon": r'(?:<link rel="icon"[^>]*>\n)+',
    "the sun or moon": r'<script id="glyphs">.*?</script>',
    "a token": r"/\* tokens \*/.*?/\* end of tokens \*/",
}


def old_parts(repo: Path, site: Path) -> list[str]:
    pen = extract(repo)
    new = build(repo, pen)

    def committed(name):
        try:
            return (site / name).read_bytes()
        except OSError:
            return b""

    pen_was, was = committed("pen.js"), committed("index.html").decode("utf-8", "replace")
    old, rest_new, rest_was = [], new, was
    for name, pattern in PARTS.items():
        a, b = (re.search(pattern, text, re.S) for text in (rest_new, rest_was))
        if (a and a.group(0)) != (b and b.group(0)) or (name == "the pen" and pen_was != pen.encode()):
            old.append(name)
        rest_new, rest_was = (re.sub(pattern, "", text, count=1, flags=re.S) for text in (rest_new, rest_was))
    if rest_new != rest_was or (not old and was.encode() != new.encode()):
        old.append("the page")
    return old


def check(repo: Path, site: Path) -> int:
    try:
        old = old_parts(repo, site)
    except Missing as e:
        print(f"check_look: the build stopped, missing: {e}")
        return 1
    if not old:
        print("check_look: pen.js and index.html are what the platform source produces")
        return 0
    for name in old:
        print(f"check_look: old: {name}")
    print("rebuild: python3 extract_pen.py <platform root> pen.js && python3 build_page.py <platform root>")
    return 1


def self_test(repo: Path) -> int:
    # (what it is, the platform file that moves on, the text there, what it becomes, the line the check must print)
    faults = [
        ("an old pen", APP_JS, b"var CARET_PEN = 3;", b"var CARET_PEN = 4;", "old: the pen"),
        ("an old mark", MARK, b"<svg ", b'<svg data-moved="1" ', "old: the mark"),
        ("an old tab icon", FAV_SVG, b"<svg ", b'<svg data-moved="1" ', "old: the tab icon"),
        ("an old sun", APP_JS, b'var SUN_D = "M ', b'var SUN_D = "M 0 0 M ', "old: the sun or moon"),
        ("a changed token", APP_CSS, b"--muted: #6b6b71", b"--muted: #6b6b70", "old: a token"),
        ("a missing anchor", APP_JS, "/* ── end of the calm pen ── */".encode(), b"",
         "missing: the marker '/* \u2500\u2500 end of the calm pen \u2500\u2500 */' in " + APP_JS),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as tmp:
        src, site = Path(tmp) / "platform", Path(tmp) / "site"
        site.mkdir()
        try:
            for rel in SOURCES:
                (src / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(repo / rel, src / rel)
            pen = extract(src)
            (site / "pen.js").write_text(pen, encoding="utf-8")
            (site / "index.html").write_text(build(src, pen), encoding="utf-8")
        except (Missing, OSError) as e:
            print(f"self-test: cannot build from {repo}: {e}")
            return 1

        def run():
            p = subprocess.run([sys.executable, "-B", __file__, str(src), str(site)], capture_output=True, text=True,
                               encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=60)
            return p.returncode, p.stdout + p.stderr

        def say(ok, what, code, out):
            nonlocal failed
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {what}: exit {code}, {out.splitlines()[0] if out else 'no output'}")

        code, out = run()
        say(code == 0, "a current copy passes", code, out)
        for what, rel, old, new, want in faults:
            good = (src / rel).read_bytes()
            if old not in good:
                say(False, f"{what} (not planted: {old!r} is not in {rel})", "-", "")
                continue
            (src / rel).write_bytes(good.replace(old, new, 1))
            code, out = run()
            (src / rel).write_bytes(good)
            named = [line for line in out.splitlines() if "old:" in line or "missing:" in line]
            say(code == 1 and len(named) == 1 and named[0].endswith(want), what, code, out)
    print(f"self-test: {'passed' if not failed else f'{failed} FAILED'}")
    return 1 if failed else 0


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--self-test"]
    if len(args) not in (1, 2) or args[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    repo = Path(args[0]).resolve()
    if "--self-test" in sys.argv[1:]:
        return self_test(repo)
    return check(repo, Path(args[1]).resolve() if len(args) == 2 else HERE)


if __name__ == "__main__":
    sys.exit(main())
