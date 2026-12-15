#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""fonts: audit font choices, suggest licence-clean faces, fetch OFL families.

Usage:
  uv run scripts/fonts.py audit <path...> [--strict] [--json]
      Scan CSS/SCSS/HTML/JS/JSX/TS/TSX/SVG/JSON/MD for font-family declarations, Google Fonts
      and Fontshare imports, next/font imports and Tailwind font utilities. Flags:
        WARN slop      an overused/AI-default face used as a chosen face
        WARN licence   a face whose licence the catalogue can't vouch for
        NOTE saturated a fine face that is the first answer everywhere (argue for it)
        NOTE itf-ffl   Fontshare closed-source face: no subsetting, no redistribution
      Only the FIRST family in a stack counts as the choice; fallbacks are ignored.
      --strict exits 1 if any WARN.
  uv run scripts/fonts.py suggest <mood> [--use display|text|both] [--all] [--json]
      Licence-clean options for a mood, plus tested pairings. `suggest list` shows moods.
  uv run scripts/fonts.py get "<Family>" [--dest fonts/] [--dry-run]
      Download an OFL/Apache/UFL family from the google/fonts GitHub repo: font files,
      the licence file, METADATA.pb and a ready-made <family>.css with @font-face rules.
  uv run scripts/fonts.py check "<Family>"
      Print what the catalogue knows (licence, status, alternatives).

Catalogue: scripts/data/fonts.json (licences verified live on the date in the file).
Stdlib only. Exit codes: 0 ok, 1 strict failure / not found, 2 usage or network error.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import safeio  # noqa: E402  (same folder; stdlib only)
DATA = os.path.join(HERE, "data", "fonts.json")
GF_RAW = "https://raw.githubusercontent.com/google/fonts/main"
SCAN_EXT = {".css", ".scss", ".sass", ".less", ".html", ".htm", ".js", ".jsx", ".ts", ".tsx",
            ".mjs", ".cjs", ".svg", ".json", ".vue", ".svelte", ".astro", ".md", ".mdx"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".venv", "venv", "__pycache__", ".work"}


def load_catalogue():
    with open(DATA, encoding="utf-8") as f:
        return json.load(f)


def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


class Catalogue:
    def __init__(self, data):
        self.data = data
        self.fam = {norm(f["family"]): f for f in data["families"]}
        self.slop = {norm(s["family"]): s for s in data["slop"]}
        self.system = {norm(s) for s in data["system"]}

    def lookup(self, name):
        k = norm(name)
        return self.fam.get(k), self.slop.get(k), k in self.system


# ---------------------------------------------------------------- audit

def split_stack(value):
    """'"Inter", system-ui, sans-serif' -> ['Inter', 'system-ui', 'sans-serif']"""
    out = []
    for part in value.split(","):
        p = part.strip().strip("'\"` ").strip()
        p = re.sub(r"\s*!important$", "", p)
        if p:
            out.append(p)
    return out


RX = {
    # CSS / inline style / SVG attribute / JS object: font-family: X  | fontFamily: 'X'
    "decl": re.compile(r"""(?ix)(?:font-family|fontFamily)\s*[:=]\s*
        (?:\{\s*)?            # JSX style={{fontFamily: ...}}
        (\[[^\]]*\]|"[^"\n]*"|'[^'\n]*'|`[^`\n]*`|[^;}{\n>]+)"""),
    # Google Fonts css / css2 URLs
    "gfonts": re.compile(r"""fonts\.googleapis\.com/css2?\?([^"')\s>]+)"""),
    # Fontshare css API
    "fontshare": re.compile(r"""api\.fontshare\.com/v2/css\?([^"')\s>]+)"""),
    # next/font/google
    "nextfont": re.compile(r"""import\s*\{([^}]*)\}\s*from\s*['"]next/font/google['"]"""),
    # CSS custom property holding a stack: --font-display: "X", serif (not --font-size etc.)
    "cssvar": re.compile(r"""(?i)--(?:font|ff|typeface)(?!-(?:size|weight|style|feature|variation|display-swap))[\w-]*\s*:\s*([^;}\n]+)"""),
    # Tailwind arbitrary font utility: font-['Inter']
    "twarb": re.compile(r"""font-\[['"]?([^\]'"]+)['"]?\]"""),
    # Tailwind config: fontFamily: { sans: ['Inter', ...], display: ["X"] }
    "twcfg": re.compile(r"""(?s)fontFamily\s*:\s*\{(.*?)\}\s*[,}]"""),
    # @font-face declared family (self-hosted)
    "fontface": re.compile(r"""(?is)@font-face\s*\{[^}]*?font-family\s*:\s*['"]?([^;'"]+)['"]?"""),
}


def families_from_gfonts(query):
    fams = []
    q = urllib.parse.unquote(query.replace("&amp;", "&"))
    for m in re.finditer(r"family=([^&:]+)", q):
        for fam in m.group(1).split("|"):  # css v1 allows | separated
            fams.append(fam.split(":")[0].replace("+", " ").strip())
    return fams


def scan_text(text):
    """Return list of (family, how, line, is_first_in_stack)."""
    found = []

    def line_of(pos):
        return text.count("\n", 0, pos) + 1

    for m in RX["gfonts"].finditer(text):
        for fam in families_from_gfonts(m.group(1)):
            found.append((fam, "google-fonts import", line_of(m.start()), True))
    for m in RX["fontshare"].finditer(text):
        for slug in re.findall(r"f\[\]=([a-z0-9-]+)", urllib.parse.unquote(m.group(1))):
            found.append((slug.replace("-", " ").title(), "fontshare import", line_of(m.start()), True))
    for m in RX["nextfont"].finditer(text):
        for name in m.group(1).split(","):
            name = name.strip().split(" as ")[0].strip()
            if name:
                found.append((name.replace("_", " "), "next/font/google", line_of(m.start()), True))
    for m in RX["fontface"].finditer(text):
        found.append((m.group(1).strip(), "@font-face", line_of(m.start()), True))
    cfg_spans = []
    for m in RX["twcfg"].finditer(text):
        cfg_spans.append((m.start(), m.end()))
        for arr in re.finditer(r"\[([^\]]*)\]", m.group(1)):
            stack = split_stack(arr.group(1))
            for i, fam in enumerate(stack):
                found.append((fam, "tailwind fontFamily", line_of(m.start() + arr.start()), i == 0))
    for m in RX["decl"].finditer(text):
        if any(a <= m.start() <= b for a, b in cfg_spans):
            continue
        if text[max(0, m.start() - 12):m.start()].rstrip().endswith("{") and "@font-face" in text[max(0, m.start() - 40):m.start()]:
            continue  # handled as @font-face
        val = m.group(1).strip().strip("[]")
        if val.startswith("{"):
            continue
        stack = split_stack(val)
        for i, fam in enumerate(stack):
            found.append((fam, "font-family", line_of(m.start()), i == 0))
    for m in RX["cssvar"].finditer(text):
        val = m.group(1).strip()
        if re.match(r"^[\d.]", val) or val.startswith("var("):
            continue  # a size/weight/reference, not a stack
        stack = split_stack(val)
        for i, fam in enumerate(stack):
            found.append((fam, "css variable", line_of(m.start()), i == 0))
    for m in RX["twarb"].finditer(text):
        found.append((m.group(1).replace("_", " "), "tailwind font-[]", line_of(m.start()), True))
    return found


def is_skippable(fam):
    f = fam.strip()
    return (not f or f.startswith(("var(", "$", "@", "{", "theme(", "--")) or "${" in f
            or f.lower() in {"inherit", "initial", "unset", "revert", "none", "normal"}
            or len(f) > 60 or re.fullmatch(r"[\d.\s]+(px|rem|em)?", f) is not None)


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        elif os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for fn in files:
                    if os.path.splitext(fn)[1].lower() in SCAN_EXT:
                        yield os.path.join(root, fn)
        else:
            print(f"fonts audit: no such path: {p}", file=sys.stderr)


def audit(paths, cat, strict=False, as_json=False):
    findings = []
    seen = set()
    for path in iter_files(paths):
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        for fam, how, line, first in scan_text(text):
            if is_skippable(fam):
                continue
            key = (path, norm(fam), line)
            if key in seen:
                continue
            seen.add(key)
            entry, slop, is_sys = cat.lookup(fam)
            loaded_from_google = how in ("google-fonts import", "next/font/google")
            rec = {"file": path, "line": line, "family": fam, "how": how, "first": first}
            if slop and first:
                lvl = "WARN" if slop["level"] == "slop" else "NOTE"
                rec.update(level=lvl, kind=slop["level"], msg=slop["why"],
                           instead=slop.get("instead", []))
            elif is_sys:
                if first and how in ("font-family", "css variable", "tailwind fontFamily", "tailwind font-[]") and norm(fam) not in {
                        "systemui", "uisansserif", "uiserif", "uimonospace", "applesystem", "sansserif", "serif", "monospace"}:
                    rec.update(level="NOTE", kind="system",
                               msg="System face as the chosen face: fine for a native-feeling UI, but not a brand voice, "
                                   "and SF/Segoe are licensed for their own platforms only (not for artwork).")
                else:
                    continue
            elif entry:
                if entry["licence"] == "ITF-FFL":
                    rec.update(level="NOTE", kind="itf-ffl",
                               msg="Fontshare ITF FFL: commercial use OK; do not subset/convert, do not commit the "
                                   "files to a public repo or hand them to contractors; not for SaaS font pickers.")
                elif not first:
                    continue
                else:
                    rec.update(level="OK", kind="catalogue", msg=f"{entry['licence']} ({entry['source']})")
            elif loaded_from_google:
                rec.update(level="OK", kind="google-fonts",
                           msg="Served by Google Fonts (OFL/Apache/UFL); not in the catalogue, so check it isn't a default.")
            elif not first:
                continue
            else:
                rec.update(level="WARN", kind="licence",
                           msg="Licence unknown to the catalogue. Find the licence file (OFL/Apache/foundry EULA) "
                               "before shipping, or run `fonts.py check` / `fonts.py get` if it is on Google Fonts.")
            findings.append(rec)

    warns = [f for f in findings if f["level"] == "WARN"]
    if as_json:
        print(json.dumps({"findings": findings, "warn": len(warns)}, indent=1))
    else:
        if not findings:
            print("fonts audit: no font declarations found")
        for f in findings:
            alt = f" -> try: {', '.join(f['instead'][:3])}" if f.get("instead") else ""
            print(f"{f['level']:4} {f['kind']:10} {f['family']!r:28} {f['file']}:{f['line']} ({f['how']}) {f['msg']}{alt}")
        n = {k: sum(1 for f in findings if f["level"] == k) for k in ("WARN", "NOTE", "OK")}
        print(f"\nsummary: {n['WARN']} WARN, {n['NOTE']} NOTE, {n['OK']} OK"
              + (" (strict: failing)" if strict and warns else ""))
    return 1 if (strict and warns) else 0


# ---------------------------------------------------------------- suggest

STOP = {"the", "and", "for", "with", "font", "fonts", "type", "typeface", "face", "faces", "that", "like", "some",
        "good", "nice", "best", "font-family", "use", "used", "looks", "look", "style"}


def _stems(text):
    """Lowercase word stems (plural s dropped, first 6 letters) of 3+ letter words: 'cartographic' ~
    'cartography', 'labels' ~ 'label', but 'cartoon' stays apart."""
    out = set()
    for w in re.findall(r"[a-z0-9]{3,}", str(text).lower()):
        if w in STOP:
            continue
        if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.add(w[:6])
    return out


def suggest_free_text(query, cat, use=None, show_all=False, as_json=False, top=8):
    """Free-text fallback for suggest ('map cartographic labels'): keyword match over every family's name,
    note, mood, mood description and use, plus mood names, aliases and pairing notes. Prints the best matches."""
    d = cat.data
    want = _stems(query)
    if not want:
        print(f"unknown mood {query!r}. Moods: {', '.join(d['moods'])}", file=sys.stderr)
        return 2
    alias_by_mood = {}
    for a, b in d["aliases"].items():
        alias_by_mood.setdefault(b, []).append(a)
    mood_score = {k: len(want & _stems(" ".join([k, v] + alias_by_mood.get(k, [])))) for k, v in d["moods"].items()}
    rows = []
    for f in d["families"]:
        if use and f["use"] not in (use, "both"):
            continue
        s = cat.slop.get(norm(f["family"]))
        status = s["level"] if s else "ok"
        if status == "slop" and not show_all:
            continue
        hay = _stems(" ".join(str(f.get(k, "")) for k in ("family", "note", "mood", "use", "foundry")))
        score = 2 * len(want & hay) + mood_score.get(f["mood"], 0)
        if score:
            rows.append(dict(f, status=status, score=score))
    rows.sort(key=lambda r: (-r["score"], {"ok": 0, "saturated": 1, "slop": 2}[r["status"]], r["family"]))
    rows = rows[:top]
    moods = [k for k, v in sorted(mood_score.items(), key=lambda kv: -kv[1]) if v][:3]
    if not rows:
        print(f"unknown mood {query!r} and no catalogue note matches it. Moods: {', '.join(d['moods'])}",
              file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps({"query": query, "moods": moods, "families": rows}, indent=1, ensure_ascii=False))
        return 0
    print(f"# {query!r} is not a mood; best keyword matches over the catalogue notes"
          + (f" (closest moods: {', '.join(moods)})" if moods else "") + "\n")
    for r in rows:
        flag = "" if r["status"] == "ok" else f" [{r['status'].upper()}]"
        print(f"- {r['family']}{flag} · {r['mood']} · {r['use']} · {r['licence']} · {r['foundry']}\n"
              f"    {r['note']}\n    {r['url']}")
    print(f"\nMoods: {', '.join(d['moods'])} (`fonts.py suggest <mood>` for the full list and pairings)")
    return 0


def suggest(mood, cat, use=None, show_all=False, as_json=False):
    d = cat.data
    if mood in ("list", "moods", ""):
        for k, v in d["moods"].items():
            n = sum(1 for f in d["families"] if f["mood"] == k)
            print(f"{k:16} {n:3}  {v}")
        print("\naliases:", ", ".join(f"{a}->{b}" for a, b in sorted(d["aliases"].items())))
        return 0
    m = d["aliases"].get(mood.lower(), mood.lower())
    if m not in d["moods"]:
        return suggest_free_text(mood, cat, use, show_all, as_json)
    rows = []
    for f in d["families"]:
        if f["mood"] != m:
            continue
        if use and f["use"] not in (use, "both"):
            continue
        s = cat.slop.get(norm(f["family"]))
        status = s["level"] if s else "ok"
        if status == "slop" and not show_all:
            continue
        rows.append(dict(f, status=status))
    rows.sort(key=lambda r: ({"ok": 0, "saturated": 1, "slop": 2}[r["status"]], r["family"]))
    pairs = [p for p in d["pairings"] if m in p["moods"]]
    if as_json:
        print(json.dumps({"mood": m, "families": rows, "pairings": pairs}, indent=1, ensure_ascii=False))
        return 0
    print(f"# {m}: {d['moods'][m]}\n")
    for r in rows:
        flag = "" if r["status"] == "ok" else f" [{r['status'].upper()}]"
        ver = "" if r.get("verified", True) else " (licence file unverified)"
        print(f"- {r['family']}{flag} · {r['use']} · {r['licence']}{ver} · {r['foundry']}\n"
              f"    {r['note']}\n    {r['url']}")
    if pairs:
        print("\n## pairings")
        for p in pairs:
            acc = f" + {p['accent']}" if p["accent"] else ""
            print(f"- {p['name']}: {p['display']} + {p['text']}{acc} ({p['use']})\n    {p['why']}")
    itf = any(r["licence"] == "ITF-FFL" for r in rows)
    if itf:
        print("\nITF-FFL (Fontshare closed source): " + d["licences"]["ITF-FFL"])
    return 0


def check(name, cat):
    entry, slop, is_sys = cat.lookup(name)
    if not (entry or slop or is_sys):
        print(f"{name}: not in catalogue. If it is on Google Fonts, `fonts.py get \"{name}\" --dry-run` will find it.")
        return 1
    if entry:
        print(json.dumps(entry, indent=1, ensure_ascii=False))
    if slop:
        print(f"{slop['level'].upper()}: {slop['why']}\ninstead: {', '.join(slop['instead'])}")
    if is_sys:
        print("system face: no download; fine for native UI, not a brand voice.")
    return 0


# ---------------------------------------------------------------- get

def http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "no-slop-studio-fonts/1.0"})
    with safeio.urlopen(req, timeout=timeout) as r:
        return safeio.read_capped(r, safeio.MAX_IMAGE_BYTES)


def find_google_dir(family):
    d = norm(family)
    for lic in ("ofl", "apache", "ufl"):
        url = f"{GF_RAW}/{lic}/{d}/METADATA.pb"
        try:
            return lic, d, http_get(url).decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    return None, d, None


def parse_metadata(meta):
    name = re.search(r'^name:\s*"([^"]+)"', meta, re.M)
    lic = re.search(r'^license:\s*"([^"]+)"', meta, re.M)
    fonts = []
    for block in re.findall(r"fonts\s*\{(.*?)\}", meta, re.S):
        g = lambda k: (re.search(rf'{k}:\s*"?([^"\n]+)"?', block) or [None, None])[1]
        fonts.append({"filename": g("filename"), "style": g("style") or "normal", "weight": g("weight") or "400"})
    axes = []
    for block in re.findall(r"axes\s*\{(.*?)\}", meta, re.S):
        tag = re.search(r'tag:\s*"([^"]+)"', block)
        lo = re.search(r"min_value:\s*([\d.\-]+)", block)
        hi = re.search(r"max_value:\s*([\d.\-]+)", block)
        if tag and lo and hi:
            axes.append((tag.group(1), float(lo.group(1)), float(hi.group(1))))
    return (name.group(1) if name else None), (lic.group(1) if lic else None), fonts, axes


def font_face_css(family, fonts, axes):
    wght = next(((lo, hi) for t, lo, hi in axes if t == "wght"), None)
    rules = []
    for f in fonts:
        fn = f["filename"]
        fmt = "truetype" if fn.endswith(".ttf") else "opentype"
        weight = f"{int(wght[0])} {int(wght[1])}" if (wght and "[" in fn) else f["weight"]
        rules.append(
            "@font-face {\n"
            f"  font-family: \"{family}\";\n"
            f"  src: url(\"./{fn}\") format(\"{fmt}\");\n"
            f"  font-weight: {weight};\n"
            f"  font-style: {f['style']};\n"
            "  font-display: swap;\n"
            "}\n")
    return "/* generated by no-slop-studio fonts.py get; convert to woff2 for the web (OFL allows it) */\n" + "\n".join(rules)


def get(family, dest, dry_run=False):
    try:
        lic, d, meta = find_google_dir(family)
    except Exception as e:  # network
        print(f"fonts get: network error: {e}", file=sys.stderr)
        return 2
    if not meta:
        print(f"fonts get: {family!r} not found in google/fonts (tried ofl/, apache/, ufl/ as '{d}'). "
              "Fontshare/Velvetyne/Collletttivo faces must be downloaded from their own site: see `fonts.py check`.",
              file=sys.stderr)
        return 1
    name, licence, fonts, axes = parse_metadata(meta)
    for f in fonts:  # file and family names come from METADATA.pb: one plain path component each
        f["filename"] = safeio.safe_name(f["filename"], default="font.ttf")
    name = safeio.safe_name(name, default="") if name else name
    lic_file = {"ofl": "OFL.txt", "apache": "LICENSE.txt", "ufl": "UFL.txt"}[lic]
    out_dir = os.path.join(dest, name or safeio.safe_name(family, default="font"))
    print(f"{name}: {licence} · google/fonts {lic}/{d} · {len(fonts)} file(s)"
          + (f" · axes {', '.join(f'{t} {lo:g}-{hi:g}' for t, lo, hi in axes)}" if axes else ""))
    if dry_run:
        for f in fonts:
            print("  ", f["filename"])
        return 0
    os.makedirs(out_dir, exist_ok=True)
    total = 0
    for f in fonts + [{"filename": lic_file}, {"filename": "METADATA.pb"}]:
        fn = f["filename"]
        url = f"{GF_RAW}/{lic}/{d}/{urllib.parse.quote(fn)}"
        try:
            blob = http_get(url, timeout=120)
        except urllib.error.HTTPError as e:
            if fn == lic_file:
                print(f"  ! licence file {fn} missing ({e.code}); do not ship without it", file=sys.stderr)
                continue
            print(f"  ! {fn}: HTTP {e.code}", file=sys.stderr)
            return 2
        with open(os.path.join(out_dir, fn), "wb") as fh:
            fh.write(blob)
        total += len(blob)
        print(f"  {fn}  {len(blob) / 1024:.0f} KB")
    css_path = os.path.join(out_dir, f"{norm(name or family)}.css")
    with open(css_path, "w", encoding="utf-8") as fh:
        fh.write(font_face_css(name or family, fonts, axes))
    print(f"saved {total / 1024:.0f} KB to {out_dir} (+ {os.path.basename(css_path)})")
    return 0


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit")
    a.add_argument("paths", nargs="+")
    a.add_argument("--strict", action="store_true")
    a.add_argument("--json", action="store_true")
    s = sub.add_parser("suggest")
    s.add_argument("mood", nargs="?", default="list")
    s.add_argument("--use", choices=["display", "text", "both"])
    s.add_argument("--all", action="store_true", help="include slop-listed faces")
    s.add_argument("--json", action="store_true")
    g = sub.add_parser("get")
    g.add_argument("family")
    g.add_argument("--dest", default="fonts")
    g.add_argument("--dry-run", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("family")
    args = ap.parse_args(argv)
    cat = Catalogue(load_catalogue())
    if args.cmd == "audit":
        return audit(args.paths, cat, args.strict, args.json)
    if args.cmd == "suggest":
        return suggest(args.mood, cat, args.use, args.all, args.json)
    if args.cmd == "get":
        return get(args.family, args.dest, args.dry_run)
    if args.cmd == "check":
        return check(args.family, cat)
    return 2


if __name__ == "__main__":
    sys.exit(main())
