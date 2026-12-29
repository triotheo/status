#!/usr/bin/env python3
"""Generate index.html, the TrioTheo status page, from the design system's own pieces.

Self-contained on purpose: Trioscript (OFL), the doodle mark, the favicon and the pen ride inside the
file, and the colour tokens, the pen and the sun and moon are read out of Back Office's app.css and app.js
in the platform repo, so the two cannot drift (check_look.py says when they have). The page makes no request
but for status.json, history.json and incidents.json beside it.
Usage: python3 build_page.py <triotheo platform root>   -> writes index.html here. Never edit index.html.
"""
import base64, json, re, sys
from pathlib import Path

from extract_pen import APP_JS, Missing, find, read

HERE = Path(__file__).resolve().parent
APP_CSS = "deploy/gcp/ops-app/static/app.css"
FONT_DIR = "webapp/learn-doodle/src/assets/fonts/trioscript"
FONTS = [(w, f"{FONT_DIR}/trioscript-{w}.woff2") for w in (400, 600, 800)]
MARK = "docs/assets/brand-logo/triotheo-mark-doodle.svg"
MARK_DARK = "docs/assets/brand-logo/triotheo-mark-doodle-reversed.svg"
FAV_SVG = "webapp/landing/public/assets/brand/triotheo-favicon.svg"
FAV_PNG = "webapp/landing/public/favicon-96.png"
# every platform file a build reads
SOURCES = [APP_JS, APP_CSS, MARK, MARK_DARK, FAV_SVG, FAV_PNG, *(path for _, path in FONTS)]


def token_blocks(css_src: str) -> tuple[str, str, str]:
    """app.css's three token rules, their comments left behind: the yarns, light, and dark's declarations"""
    def body(opener):
        inner = find(rf"^{re.escape(opener)}(.*?)^\}}$", css_src, f"the token rule '{opener.splitlines()[0]}'", APP_CSS).group(1)
        lines = (l.rstrip() for l in re.sub(r"/\*.*?\*/", " ", inner, flags=re.S).split("\n"))
        return "\n".join(l for l in lines if l)
    yarns = body(":root {\n  --brand-gold")
    light = body(':root, :root[data-theme="light"] {')
    dark = body(':root[data-theme="dark"] {')
    return f":root {{\n  --brand-gold{yarns}\n}}", f':root, :root[data-theme="light"] {{\n{light}\n}}', dark


def css(faces: str, yarns: str, light: str, dark: str) -> str:
    return f"""
{faces}
/* Trioscript — TrioTheo's typeface, a modified Fredoka under the SIL OFL 1.1 (OFL.txt) */
/* tokens */
{yarns}
{light}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
{dark}
  }}
}}
:root[data-theme="dark"] {{
{dark}
}}
/* end of tokens */
/* the page's own: app.css has no label purple */
:root {{ --label-purple: color-mix(in srgb, var(--brand-purple) 80%, #000000); }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; }}
body {{
  font-family: "Trioscript", ui-rounded, "SF Pro Rounded", system-ui, -apple-system, sans-serif;
  font-size: 16px; font-weight: 400; letter-spacing: 0.02em; line-height: 1.5;
  background: var(--bg); color: var(--ink); -webkit-font-smoothing: antialiased;
}}
a {{ color: inherit; }}
.page {{ max-width: 760px; margin: 0 auto; padding: 36px 20px 80px; }}
.brand {{ display: flex; align-items: center; gap: 14px; margin-bottom: 22px; }}
.mark {{ width: 48px; height: 48px; flex: none; }}
.mark img {{ width: 100%; height: 100%; display: block; }}
.mark .dark {{ display: none; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) .mark .light {{ display: none; }} :root:not([data-theme="light"]) .mark .dark {{ display: block; }} }}
:root[data-theme="dark"] .mark .light {{ display: none; }} :root[data-theme="dark"] .mark .dark {{ display: block; }}
.eyebrow {{ display: block; font-size: 13px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: var(--label-purple); margin-bottom: 2px; }}
h1 {{ margin: 0; font-size: 32px; font-weight: 800; letter-spacing: 0.05em; line-height: 1.15; color: var(--headline-ink); text-wrap: balance; }}
.sub {{ margin: 4px 0 0; font-size: 15px; font-weight: 600; color: var(--muted); }}
.brand-text {{ min-width: 0; flex: 1; }}
/* the header is the Settings page's row: a back coin, the title, the theme coin where the gear sits; both coins
   are CoinBack's 54px */
.hcoin {{ flex: none; width: 54px; height: 54px; border: 0; background: none; padding: 0; cursor: pointer; position: relative; display: grid; place-items: center; text-decoration: none; }}
.hcoin .btn-svg {{ position: absolute; inset: 0; pointer-events: none; }}
.hcoin svg.glyph {{ position: relative; width: 32px; height: 32px; }}
/* the sun and moon at 26px at every width (TopBar's THEME_GLYPH_PX); a coin's mark is its fill at 60% to black */
.theme svg.glyph {{ width: 26px; height: 26px; }}
.theme {{ color: color-mix(in srgb, var(--toggle-coin) 60%, #000000); }}
.back {{ color: color-mix(in srgb, var(--brand-blue) 60%, #000); }}
/* the pen's drawn svgs carry no style of their own: Back Office sizes them from app.css, this page from here */
.btn-svg svg, .coin > svg {{ position: absolute; inset: 0; width: 100%; height: 100%; overflow: visible; }}
/* the pen draws a card into a viewBox padded 6px on every side; the SVG's box is padded the same
   or `meet` fits the taller viewBox to a wide card's height and shrinks its width (measured) */
.card .btn-svg {{ position: absolute; inset: -6px; pointer-events: none; }}
.card {{ position: relative; padding: 18px 20px; margin-bottom: 18px; }}
.card > :not(.btn-svg) {{ position: relative; }}
h2 {{ margin: 0 0 12px; font-size: 13px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; color: var(--label-purple); }}
/* THE BANNER — the state as one filled card, the githubstatus shape in the house pen */
.banner {{ padding: 20px 22px; color: #fff; }}
.banner .btn-svg {{ inset: -6px; }}
.banner-title {{ font-size: 24px; font-weight: 800; letter-spacing: 0.03em; line-height: 1.2; }}
.checked {{ margin: -6px 0 18px; font-size: 13px; font-weight: 600; color: var(--muted); letter-spacing: 0.02em; }}
/* COMPONENTS — a name, a status word, a thin uptime strip, the caption under it */
.row {{ padding: 12px 0; border-top: var(--row-rule-w) solid var(--nav-border); }}
.row:first-of-type {{ border-top: 0; padding-top: 2px; }}
/* a name never runs into its status: it wraps between words, and if a word still cannot fit, the status drops a line */
.row-top {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }}
.name {{ flex: 1; min-width: min-content; font-size: 18px; font-weight: 800; color: var(--headline-ink); letter-spacing: 0.02em; }}
.status {{ display: inline-flex; align-items: center; gap: 7px; margin-left: auto; font-size: 14px; font-weight: 800; letter-spacing: 0.02em; white-space: nowrap; }}
/* the yarns' readable inks, per theme (app.css) */
.status.up {{ color: var(--ink-green); }}
.status.down {{ color: var(--ink-scarlet); }}
.coin {{ position: relative; flex: none; width: 18px; height: 18px; }}
/* THE DAY TUBES: each day is Learn's progress-bar tube stood on its end, the sunken ground and the fill in the
   day's yarn, one line each; a day with no check is the empty tube. One SVG per strip, drawn at the strip's real
   width and redrawn when it changes */
.days {{ position: relative; height: 34px; margin-top: 12px; }}
.days svg {{ position: absolute; left: -4px; top: -4px; overflow: visible; display: block; }}
.days-cap {{ display: flex; justify-content: space-between; align-items: baseline; margin-top: 5px; font-size: 12px; font-weight: 600; color: var(--muted); letter-spacing: 0.03em; font-variant-numeric: tabular-nums; }}
.days-cap b {{ color: var(--muted); font-weight: 800; }}
/* PAST INCIDENTS — a day at a time, newest first, a week to a page */
.dayblk {{ padding: 14px 0 12px; border-top: var(--row-rule-w) solid var(--nav-border); }}
.dayblk:first-of-type {{ border-top: 0; padding-top: 2px; }}
.dayhd {{ font-size: 16px; font-weight: 800; color: var(--headline-ink); letter-spacing: 0.02em; }}
.none {{ margin: 6px 0 0; font-size: 14px; font-weight: 600; color: var(--muted); }}
.inc {{ margin-top: 10px; }}
.inc-title {{ display: flex; align-items: center; gap: 8px; font-size: 17px; font-weight: 800; color: var(--ink-scarlet); letter-spacing: 0.02em; }}
.inc-title.over {{ color: var(--headline-ink); }}
.upd {{ display: grid; grid-template-columns: auto 1fr; column-gap: 10px; row-gap: 2px; margin-top: 8px; padding-left: 26px; }}
.upd b {{ font-size: 14px; font-weight: 800; color: var(--headline-ink); letter-spacing: 0.03em; }}
.upd span {{ font-size: 14px; color: var(--ink); }}
.upd small {{ grid-column: 2; font-size: 12px; font-weight: 600; color: var(--muted); font-variant-numeric: tabular-nums; }}
.quiet {{ font-size: 15px; font-weight: 600; color: var(--muted); }}
.more {{ display: flex; align-items: center; justify-content: center; gap: 16px; margin-top: 14px; padding-top: 12px; border-top: var(--row-rule-w) solid var(--nav-border); }}
.pcoin {{ position: relative; width: 54px; height: 54px; border: 0; background: none; padding: 0; cursor: pointer; display: grid; place-items: center; flex: none; }}
.pcoin:disabled {{ cursor: default; }}
.pcoin .btn-svg {{ position: absolute; inset: 0; pointer-events: none; }}
.pcoin .glyph {{ position: relative; width: 32px; height: 32px; }}
.pcount {{ min-width: 64px; text-align: center; font-size: 15px; font-weight: 800; letter-spacing: 0.04em; color: var(--headline-ink); font-variant-numeric: tabular-nums; }}

.foot {{ margin-top: 28px; font-size: 14px; font-weight: 600; color: var(--muted); display: flex; flex-wrap: wrap; gap: 6px 18px; }}
.foot a {{ color: var(--brand-blue); text-decoration: none; font-weight: 800; }}
@media (max-width: 480px) {{ .page {{ padding: 24px 16px 64px; }} .banner-title {{ font-size: 20px; }} .days {{ height: 30px; }} .upd {{ grid-template-columns: 1fr; padding-left: 0; }} .upd small {{ grid-column: 1; }} }}
/* the narrow header: under 346px "Status" at 32px no longer fits the usual column, so the title gets room first
   (tighter gaps and sides, a smaller mark; the coins stay 54px). It holds 32px down to 306px and is 29px below,
   the most that fits at 296px. The cards give up some side too, so "triotheo.com" keeps one line with its status */
@media (max-width: 345px) {{ .page {{ padding-left: 10px; padding-right: 10px; }} .brand {{ gap: 8px; }} .mark {{ width: 36px; height: 36px; }} .card.sk {{ padding-left: 12px; padding-right: 12px; }} .row-top {{ gap: 8px; }} }}
@media (max-width: 305px) {{ h1 {{ font-size: 29px; }} }}
"""

JS = r"""
var ST = {};   // the page's state (S is the pen's svg maker)
var SVG_STYLE = "position:absolute;inset:0;width:100%;height:100%;overflow:visible";   // the one drawing built as a string
function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]; }); }
function ago(iso) { var m = Math.round((Date.now() - new Date(iso).getTime()) / 60000); if (m < 1) return "just now"; if (m < 60) return m + " min ago"; var h = Math.round(m / 60); if (h < 48) return h + (h === 1 ? " hour ago" : " hours ago"); return Math.round(h / 24) + " days ago"; }
function clock(iso) { return new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" }); }
function dateHd(d) { return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }); }
function dur(a, b) { var m = Math.max(1, Math.round((new Date(b || Date.now()) - new Date(a)) / 60000)); return m < 60 ? m + " min" : (m / 60).toFixed(1).replace(/\.0$/, "") + " h"; }
function localDay(iso) { var d = new Date(iso); return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); }
/* a FILLED drawn card, the banner: one line at CARD_LINE, the fill in the line's own path */
function fillCard(el, yarn) {
  el.dataset.yarn = yarn;
  /* every render refills the banner, so the redraw reads the span and the yarn at draw time */
  once(el, function () {
    var wrap = el.querySelector(".btn-svg"), w = el.offsetWidth, h = el.offsetHeight; if (!wrap || !w || !h) return;
    var cl = calmCardLine(w, h, 20, +el.dataset.seed), face = el.dataset.yarn;
    wrap.innerHTML = '<svg viewBox="-6 -6 ' + (w + 12) + ' ' + (h + 12) + '" aria-hidden="true" style="' + SVG_STYLE + '">'
      + '<path d="' + cl.d + '" transform="' + cl.t + '" fill="' + face + '" stroke="' + mix(face, 78) + '" stroke-width="' + CARD_LINE + '" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  });
}
var YARN = { up: "var(--brand-green)", partial: "var(--brand-orange)", down: "var(--brand-scarlet)" };
function drawStrip(el) {
  var list = (ST.strips || {})[el.dataset.id], W = el.clientWidth, H = el.clientHeight; if (!list || !W || !H) return;
  // a PILL, never a bean: a day's tube is at most 14px wide, centred in its thirtieth of the strip (at ~23px a slot on
  // a desktop a tube that filled it was nearly round), so the ends of the strip still meet "30 days ago" and "today"
  var n = list.length, slot = W / n, w = Math.min(slot - 3, 14), base = 9861 + (+el.dataset.seed) * 7, out = "";
  list.forEach(function (d, i) {
    var s = base + i * 13, yarn = YARN[d.cls], x = (i * slot + (slot - w) / 2).toFixed(1);
    var tr = calmPillLine(w, H, s), bar = calmPillLine(w, H, s + 1);
    out += '<g transform="translate(' + x + ' 0)"><title>' + esc(d.tip) + '</title>'
      + '<path d="' + tr.d + '" transform="' + tr.t + '" fill="var(--coin-ghost)" stroke="var(--nav-border)" stroke-width="' + PILL_LINE + '" stroke-linecap="round"/>'
      + (yarn ? '<path d="' + bar.d + '" transform="' + bar.t + '" fill="' + yarn + '" stroke="color-mix(in srgb, ' + yarn + ' 78%, #000000)" stroke-width="' + PILL_LINE + '" stroke-linecap="round"/>' : "")
      + '</g>';
  });
  el.innerHTML = '<svg width="' + (W + 8) + '" height="' + (H + 8) + '" viewBox="-4 -4 ' + (W + 8) + ' ' + (H + 8) + '" aria-hidden="true">' + out + '</svg>';
}
function drawStrips() {
  var box = document.getElementById("services");
  box.querySelectorAll(".days").forEach(drawStrip);
  // one observer for every strip: the rows are rebuilt each load, so an observer per strip would pile up
  if (!box.watched && window.ResizeObserver) { box.watched = true; new ResizeObserver(function () { box.querySelectorAll(".days").forEach(drawStrip); }).observe(box); }
}
var WORD = { up: "All systems operational", partial: "Partial outage", down: "Major outage" };
var ROWWORD = { up: "Operational", down: "Outage" };
function render() {
  var st = ST.status, hist = ST.history || [], inc = ST.incidents || [];
  var banner = document.getElementById("banner");
  banner.innerHTML = '<span class="btn-svg"></span><div class="banner-title">' + esc(WORD[st.overall]) + '</div>';
  fillCard(banner, YARN[st.overall]);
  document.getElementById("checked").textContent = "Checked " + ago(st.checked_at) + " · every " + st.every_minutes + " minutes from " + st.source;
  var days = []; for (var i = 29; i >= 0; i--) days.push(localDay(new Date(Date.now() - i * 864e5).toISOString()));
  var rows = "", seed = 100;
  Object.keys(st.services).forEach(function (id) {
    var s = st.services[id], mine = hist.filter(function (h) { return h.s && h.s[id]; });
    var up = mine.filter(function (h) { return h.s[id] === "up"; }).length, pct = mine.length ? Math.round(1000 * up / mine.length) / 10 : null;
    var byDay = {}; mine.forEach(function (h) { var k = localDay(h.t); byDay[k] = byDay[k] || { n: 0, d: 0 }; byDay[k].n++; if (h.s[id] !== "up") byDay[k].d++; });
    var list = days.map(function (k) { var b = byDay[k]; var cls = !b ? "" : b.d === 0 ? "up" : b.d === b.n ? "down" : "partial";
      return { cls: cls, tip: k + (b ? ": " + (b.n - b.d) + " of " + b.n + " checks up" : ": no checks") }; });
    (ST.strips = ST.strips || {})[id] = list;
    var tally = { up: 0, partial: 0, down: 0, "": 0 }; list.forEach(function (d) { tally[d.cls]++; });
    var said = [[tally.up, "all up"], [tally.partial, "partly down"], [tally.down, "down"], [tally[""], "with no checks"]]
      .filter(function (x) { return x[0]; }).map(function (x) { return x[0] + (x[0] === 1 ? " day " : " days ") + x[1]; }).join(", ");
    var strip = '<div class="days" data-id="' + esc(id) + '" data-seed="' + seed + '" role="img" aria-label="Last 30 days: ' + said + '"></div>';
    var seen = Object.keys(byDay).length;
    rows += '<div class="row"><div class="row-top"><span class="name">' + esc(s.name) + '</span>'
      + '<span class="status ' + esc(s.state) + '" title="' + (s.state === "up" ? esc(s.ms) + " ms" : esc(s.note || "no answer")) + '"><span class="coin" data-yarn="' + YARN[s.state] + '" data-seed="' + (seed += 13) + '" aria-hidden="true"></span>' + ROWWORD[s.state] + '</span></div>'
      + strip
      + '<div class="days-cap"><span>30 days ago</span><b>' + (pct === null ? "no checks yet" : pct + "% uptime over " + seen + (seen === 1 ? " day" : " days")) + '</b><span>today</span></div></div>';
  });
  document.getElementById("services").innerHTML = rows;
  drawStrips();
  // the last SEVEN days, newest first: each day its incidents, or the line that it had none; the pager's coins
  // step a week at a time, as far as the 30 days of history go
  var byStart = {};
  inc.forEach(function (x) { var k = localDay(x.started); (byStart[k] = byStart[k] || []).push(x); });
  function dayBlock(d) {
    var dt = new Date(Date.now() - d * 864e5), k = localDay(dt.toISOString()), list = (byStart[k] || []).slice().reverse();
    var h = '<div class="dayblk"><div class="dayhd">' + esc(dateHd(dt)) + '</div>';
    if (!list.length) h += '<p class="none">' + (d === 0 ? "No incidents reported today." : "No incidents reported.") + '</p>';
    list.forEach(function (x) {
      h += '<div class="inc"><div class="inc-title' + (x.ended ? " over" : "") + '"><span class="coin" data-yarn="' + (x.ended ? YARN.up : YARN.down) + '" data-seed="' + (700 + d) + '" aria-hidden="true"></span>' + esc(x.name) + (x.ended ? " outage" : " is down") + '</div><div class="upd">';
      if (x.ended) h += '<b>Recovered</b><span>' + esc(x.name) + ' answered again, after about ' + esc(dur(x.started, x.ended)) + '.</span><small>' + esc(dateHd(new Date(x.ended))) + ', ' + esc(clock(x.ended)) + '</small>';
      else h += '<b>Ongoing</b><span>Still down, ' + esc(dur(x.started)) + ' so far. Checked again every ' + esc(st.every_minutes) + ' minutes.</span><small>' + esc(dateHd(new Date())) + ', ' + esc(clock(new Date().toISOString())) + '</small>';
      h += '<b>Detected</b><span>' + esc(x.note ? x.note + " on two checks in a row." : "No answer on two checks in a row.") + '</span><small>' + esc(dateHd(new Date(x.started))) + ', ' + esc(clock(x.started)) + '</small></div></div>';
    });
    return h + '</div>';
  }
  var PAGE = 7, MAXD = 30, pages = Math.ceil(MAXD / PAGE), page = Math.min(Math.max(ST.page || 0, 0), pages - 1), html = "";
  for (var d = page * PAGE; d < Math.min((page + 1) * PAGE, MAXD); d++) html += dayBlock(d);
  document.getElementById("incidents").innerHTML = html;
  // THE PAGER: a back coin and a forward coin in CoinBack's dress, the count between them; the coin with nowhere
  // to go is ghosted, never hidden (a hidden control reads as a bug)
  var more = document.getElementById("more");
  more.innerHTML = '<button type="button" class="pcoin" data-dir="-1" aria-label="Newer week"' + (page === 0 ? " disabled" : "") + '><span class="btn-svg"></span><svg class="glyph" viewBox="0.1 0 24 24" aria-hidden="true"><path d="' + caretPath("left") + '" fill="none" stroke="currentColor" stroke-width="' + CARET_PEN + '" stroke-linecap="round" stroke-linejoin="round"/></svg></button>'
    + '<span class="pcount">' + (page + 1) + ' of ' + pages + '</span>'
    + '<button type="button" class="pcoin is-right" data-dir="1" aria-label="Older week"' + (page === pages - 1 ? " disabled" : "") + '><span class="btn-svg"></span><svg class="glyph" viewBox="-0.1 0 24 24" aria-hidden="true"><path d="' + caretPath("left") + '" fill="none" stroke="currentColor" stroke-width="' + CARET_PEN + '" stroke-linecap="round" stroke-linejoin="round" transform="translate(24 0) scale(-1 1)"/></svg></button>';
  more.querySelectorAll(".pcoin").forEach(function (b) {
    pagerCoin(b, b.disabled);
    b.addEventListener("click", function () { ST.page = page + (+b.dataset.dir); render(); });
  });
  document.querySelectorAll(".coin").forEach(function (c) { put(c, [coinFace(+c.dataset.seed, c.dataset.yarn)]); });
  document.querySelectorAll(".card.sk").forEach(sketch);
}
// every coin on the page is Back Office's coinFace: a true circle, its ring the fill's 78%
function pagerCoin(el, ghost) {
  var face = coinFace(9021, ghost ? "var(--coin-ghost)" : "var(--brand-blue)");
  if (ghost) face.lastChild.setAttribute("stroke", "var(--nav-border)");   // a ghost coin keeps the grey line
  put(el.querySelector(".btn-svg"), [face]);
  el.style.color = ghost ? "var(--divider-ink)" : mix("var(--brand-blue)", 60);
}
function backInit() {
  var a = document.getElementById("back");
  put(a.querySelector(".btn-svg"), [coinFace(9021, "var(--brand-blue)")]);
  a.querySelector(".glyph").setAttribute("viewBox", "0.1 0 24 24");
  a.querySelector(".glyph").innerHTML = '<path d="' + caretPath("left") + '" stroke="currentColor" stroke-width="' + CARET_PEN + '" stroke-linecap="round" stroke-linejoin="round" fill="none"/>';
}
function themeInit() {
  var t = null; try { t = localStorage.getItem("triotheo-status-theme"); } catch (e) {}
  if (t === "dark" || t === "light") document.documentElement.setAttribute("data-theme", t);
  var b = document.getElementById("theme");
  function isDark() { var a = document.documentElement.getAttribute("data-theme"); return a === "dark" || (!a && matchMedia("(prefers-color-scheme: dark)").matches); }
  function draw() { var dark = isDark();
    put(b.querySelector(".btn-svg"), [coinFace(9733, "var(--toggle-coin)")]);
    b.querySelector(".glyph").setAttribute("viewBox", dark ? SUN_BOX : MOON_BOX);
    b.querySelector(".glyph").innerHTML = '<path d="' + (dark ? SUN_D : MOON_D) + '"/>';
    b.setAttribute("aria-label", dark ? "Switch to light" : "Switch to dark"); }
  b.addEventListener("click", function () { var next = isDark() ? "light" : "dark"; document.documentElement.setAttribute("data-theme", next); try { localStorage.setItem("triotheo-status-theme", next); } catch (e) {} draw(); });
  draw();
}
function load() {
  var q = "?t=" + Date.now();
  Promise.all(["status.json", "history.json", "incidents.json"].map(function (f) { return fetch(f + q, { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }); }))
    .then(function (r) { ST.status = r[0]; ST.history = r[1] || []; ST.incidents = r[2] || [];
      var ready = (document.fonts && document.fonts.ready) ? document.fonts.ready : Promise.resolve();
      ready.then(function () {
        if (!ST.status) { document.getElementById("banner").innerHTML = '<p class="quiet">No check has run yet.</p>'; document.querySelectorAll(".card.sk").forEach(sketch); return; }
        render(); }); });
}
backInit(); themeInit(); load(); setInterval(load, 120000);
"""


def build(repo: Path, pen: str) -> str:
    """index.html as text, from the platform checkout and the pen; writes nothing"""
    def uri(rel, mime):
        return f"data:{mime};base64,{base64.b64encode(read(repo, rel)).decode('ascii')}"

    js = read(repo, APP_JS).decode("utf-8")
    # the theme coin's glyphs, boxes and weight are Back Office's (TopBar.tsx's there)
    sun_box, moon_box = find(r'^var SUN_BOX = "([^"\n]+)", MOON_BOX = "([^"\n]+)";', js, "var SUN_BOX, MOON_BOX").groups()
    theme_pen = find(r"^var THEME_PEN = ([0-9.]+);", js, "var THEME_PEN").group(1)
    sun_d = find(r'^var SUN_D = "([^"\n]+)";', js, "var SUN_D").group(1)
    # the moon is Lucide's, so its licence notice travels with the path
    notice, moon_d = find(r'^(/\*!(?:(?!\*/).)*?ISC License(?:(?!\*/).)*\*/)\nvar MOON_D = "([^"\n]+)";', js, "var MOON_D under its ISC License notice").groups()
    faces = "\n".join(
        f'@font-face {{ font-family: "Trioscript"; src: url("{uri(path, "font/woff2")}") format("woff2"); '
        f'font-weight: {w}; font-style: normal; font-display: swap; }}' for w, path in FONTS)
    style = css(faces, *token_blocks(read(repo, APP_CSS).decode("utf-8")))
    undefined = sorted(set(re.findall(r"var\((--[\w-]+)", style + JS)) - set(re.findall(r"(--[\w-]+)\s*:", style)))
    if undefined:
        raise Missing(f"the token {', '.join(undefined)} in {APP_CSS}")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>TrioTheo Status</title>
<meta name="description" content="Is triotheo.com up right now? Live checks of the site, the Learn lessons and the API, from outside the server.">
<meta name="robots" content="noindex">
<link rel="icon" type="image/png" sizes="96x96" href="{uri(FAV_PNG, 'image/png')}">
<link rel="icon" type="image/svg+xml" href="{uri(FAV_SVG, 'image/svg+xml')}">
<style>{style}</style>
</head>
<body>
<main class="page">
  <header class="brand">
    <a id="back" class="hcoin back" href="https://triotheo.com/" aria-label="Back to triotheo.com" title="Back to triotheo.com"><span class="btn-svg"></span><svg class="glyph" viewBox="0 0 24 24" aria-hidden="true"></svg></a>
    <span class="mark" aria-hidden="true"><img class="light" alt="" src="{uri(MARK, 'image/svg+xml')}"><img class="dark" alt="" src="{uri(MARK_DARK, 'image/svg+xml')}"></span>
    <div class="brand-text"><span class="eyebrow">TrioTheo</span><h1>Status</h1><p class="sub">Is triotheo.com up right now?</p></div>
    <button id="theme" class="hcoin theme" type="button" aria-label="Switch theme"><span class="btn-svg"></span><svg class="glyph" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="{theme_pen}" stroke-linecap="round" stroke-linejoin="round"></svg></button>
  </header>
  <section id="banner" class="card banner" data-seed="9701"><span class="btn-svg"></span></section>
  <p id="checked" class="checked"></p>
  <section class="card sk" data-seed="9702" data-radius="20"><span class="btn-svg"></span><h2>Components</h2><div id="services"></div></section>
  <section class="card sk" data-seed="9703" data-radius="20"><span class="btn-svg"></span><h2>Past incidents</h2><div id="incidents"></div><div id="more" class="more"></div></section>
  <footer class="foot"><span>Checked from GitHub&rsquo;s runners and served from GitHub Pages, so this page stays up when the site does not.</span></footer>
</main>
<script id="pen">{pen}</script>
<script id="glyphs">var SUN_D = {json.dumps(sun_d)}, SUN_BOX = {json.dumps(sun_box)}, MOON_BOX = {json.dumps(moon_box)};
{notice}
var MOON_D = {json.dumps(moon_d)};</script>
<script>{JS}</script>
</body>
</html>
"""


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: build_page.py <triotheo platform root>", file=sys.stderr)
        return 2
    try:
        html = build(Path(sys.argv[1]), (HERE / "pen.js").read_text(encoding="utf-8"))
    except Missing as e:
        print(f"build_page stopped, missing: {e}", file=sys.stderr)
        return 1
    (HERE / "index.html").write_text(html, encoding="utf-8")
    print(f"index.html: {len(html.encode()) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
