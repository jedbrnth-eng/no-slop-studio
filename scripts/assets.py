# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Free, licence-clean assets with provenance. Stdlib only.

Usage:
  assets.py polyhaven search <query> [--type hdris|textures|models] [--limit 12] [--json]
  assets.py polyhaven get <slug> [--res 1k|2k|4k|8k] [--format hdr|exr|gltf|blend|fbx|jpg|png]
                          [--maps Diffuse,nor_gl,Rough,arm] [--out assets/]
  assets.py ambientcg search <query> [--type material|hdri|3d-model|decal|...] [--limit 12] [--json]
  assets.py ambientcg get <AssetId> [--res 1K-JPG|2K-JPG|1K|2K...] [--out assets/] [--keep-zip]
  assets.py manifest <dir> [--allow LIC,...]
  assets.py verify <dir> [--allow LIC,...] [--strict]

Every `get` writes the files to <out>/<slug>/ and appends one entry per file to
<out>/<slug>/provenance.json (the shared list format, see provenance.py): file (relative path), sha256,
bytes, kind="asset", source, source_url, download_url, author, licence (SPDX-style), title, retrieved.
`manifest` hashes every file under <dir>, joins it to the provenance entries and writes
<dir>/manifest.json + <dir>/LICENSES.md (CC-BY credits first). Files with no provenance are
listed as orphans.
`verify` exits 1 when any file has no provenance, a sha256 that no longer matches, or bytes that don't
match the extension (HTML error page saved as .zip, PNG saved as .jpg). Third-party downloads
(kind=asset, or legacy entries with a source and no model) must also have a licence on the allow list,
a real asset-page source_url and, for CC-BY, an author. Entries for things you made (gen_image.py,
meshy.py, blender_render.py renders) need a model/provider or owner instead; a licence on them is
checked only when present.

Default allow list: CC0-1.0, PDM-1.0, CC-BY-4.0, OFL-1.1, MIT, Apache-2.0, ISC, plus
"owned" (the user's own work or a paid-plan generation; needs a `model` or `owner` field).
Rejected by default: anything NC, ND, SA, "editorial", CC-BY-3.0 and older, unknown.
Poly Haven's API terms ask for a User-Agent naming the tool; this script sends one.
"""
import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import provenance as provlib  # noqa: E402  (same folder; stdlib only; one ledger format for every script)
import safeio  # noqa: E402  (same folder; stdlib only)

UA = "no-slop-studio-assets/1.0 (+https://github.com/jedbrnth-eng/no-slop-studio)"
PH_API = "https://api.polyhaven.com"
ACG_API = "https://ambientcg.com/api/v3/assets"

DEFAULT_ALLOW = ["CC0-1.0", "PDM-1.0", "CC-BY-4.0", "OFL-1.1", "MIT", "Apache-2.0", "ISC", "owned"]
META_FILES = {"provenance.json", "manifest.json", "LICENSES.md", ".DS_Store", "render_report.json"}


# ---------------------------------------------------------------- helpers
def http_get(url, accept="application/json", timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with safeio.urlopen(req, timeout=timeout) as r:
        return safeio.read_capped(r, safeio.MAX_PAGE_BYTES)


def get_json(url):
    return json.loads(http_get(url).decode("utf-8"))


def download(url, dest, expect_md5=None):
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    md5 = hashlib.md5()
    tmp = dest + ".part"
    try:
        with safeio.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
            safeio.copy_capped(r, f, safeio.MAX_ASSET_BYTES, on_chunk=md5.update)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    if expect_md5 and md5.hexdigest() != expect_md5:
        os.remove(tmp)
        raise RuntimeError(f"md5 mismatch for {url}")
    os.replace(tmp, dest)
    return dest


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def today():
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def add_provenance(folder, entries):
    """Append entries to folder/provenance.json (shared list format), replacing any entry for the same file."""
    return provlib.upsert(folder, entries)


def entry_for(folder, path, **meta):
    full = os.path.join(folder, path)
    e = {"file": path, "sha256": sha256(full), "bytes": os.path.getsize(full), "kind": "asset"}
    e.update(meta)
    e.setdefault("retrieved", today())
    return e


# ---------------------------------------------------------------- licences
def norm_licence(raw):
    """Map free-text licence names onto SPDX-style ids. Unknown -> returned as-is."""
    if not raw:
        return ""
    s = str(raw).strip()
    k = re.sub(r"[\s_]+", "-", s.lower())
    if k in ("owned", "own", "self", "generated-owned"):
        return "owned"
    if "zero" in k or k.startswith("cc0") or k in ("cc-0",):
        return "CC0-1.0"
    if "public-domain-mark" in k or k in ("pdm", "pdm-1.0", "pd", "public-domain"):
        return "PDM-1.0"
    if k in ("mit", "mit-license"):
        return "MIT"
    if k in ("isc", "isc-license"):
        return "ISC"
    if k.startswith("apache"):
        return "Apache-2.0"
    if k in ("ofl", "ofl-1.1", "sil-ofl", "sil-open-font-license", "sil-ofl-1.1") or "open-font" in k:
        return "OFL-1.1"
    if "attribution" in k or k.startswith("cc-by") or k.startswith("ccby"):
        ver = re.search(r"(\d\.\d)", k)
        ver = ver.group(1) if ver else "4.0"
        parts = ["CC-BY"]
        if "noncommercial" in k or "-nc" in k:
            parts.append("NC")
        if "noderiv" in k or "-nd" in k:
            parts.append("ND")
        if "sharealike" in k or "-sa" in k:
            parts.append("SA")
        return "-".join(parts) + "-" + ver
    return s


def licence_problem(lic, allow):
    """Return None if allowed, else a reason string."""
    if not lic:
        return "no licence recorded"
    if lic in allow:
        return None
    low = lic.lower()
    for bad, why in (("-nc", "NonCommercial"), ("-nd", "NoDerivatives"), ("-sa", "ShareAlike"),
                     ("editorial", "editorial-only")):
        if bad in low:
            return f"{lic}: {why} is not allowed in shipped work"
    if lic.startswith("CC-BY-") and lic != "CC-BY-4.0":
        return f"{lic}: older CC BY version; re-source or pass --allow {lic} after a manual check"
    return f"{lic}: not in allow list ({', '.join(allow)})"


# ---------------------------------------------------------------- magic bytes
TEXT_EXT = {".gltf", ".json", ".obj", ".mtl", ".txt", ".md", ".csv", ".svg", ".usda", ".mtlx",
            ".tres", ".xml", ".html", ".htm", ".css", ".js"}


def sniff(path):
    """Return a short kind for the file's real content."""
    with open(path, "rb") as f:
        b = f.read(64)
    if b.startswith(b"\x89PNG"):
        return "png"
    if b.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    if b[:4] == b"RIFF" and b[8:12] == b"WAVE":
        return "wav"
    if b.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if b.startswith((b"#?RADIANCE", b"#?RGBE")):
        return "hdr"
    if b.startswith(b"\x76\x2f\x31\x01"):
        return "exr"
    if b.startswith(b"glTF"):
        return "glb"
    if b.startswith(b"PK\x03\x04") or b.startswith(b"PK\x05\x06"):
        return "zip"
    if b.startswith(b"BLENDER"):
        return "blend"
    if b.startswith(b"Kaydara FBX Binary"):
        return "fbx"
    if b.startswith(b"OggS"):
        return "ogg"
    if b.startswith(b"fLaC"):
        return "flac"
    if b.startswith(b"ID3") or (len(b) > 1 and b[0] == 0xFF and (b[1] & 0xE0) == 0xE0):
        return "mp3"
    if b[4:8] == b"ftyp":
        return "mp4"
    if b.startswith(b"\x1aE\xdf\xa3"):
        return "webm"
    if b.startswith(b"%PDF"):
        return "pdf"
    if b.startswith((b"II*\x00", b"MM\x00*")):
        return "tif"
    if b.startswith(b"\x00\x01\x00\x00") or b.startswith(b"true"):
        return "ttf"
    if b.startswith(b"OTTO"):
        return "otf"
    if b.startswith(b"wOFF"):
        return "woff"
    if b.startswith(b"wOF2"):
        return "woff2"
    if b.startswith(b"PXR-USDC"):
        return "usdc"
    head = b.lstrip().lower()
    if head.startswith((b"<!doctype html", b"<html")):
        return "html"
    try:
        b.decode("utf-8")
        return "text"
    except UnicodeDecodeError:
        return "binary"


EXT_KINDS = {
    ".png": {"png"}, ".jpg": {"jpg"}, ".jpeg": {"jpg"}, ".webp": {"webp"}, ".gif": {"gif"},
    ".hdr": {"hdr"}, ".exr": {"exr"}, ".glb": {"glb"}, ".zip": {"zip"}, ".usdz": {"zip"},
    ".blend": {"blend"}, ".blend1": {"blend"}, ".fbx": {"fbx", "text"}, ".wav": {"wav"},
    ".ogg": {"ogg"}, ".oga": {"ogg"}, ".flac": {"flac"}, ".mp3": {"mp3"},
    ".mp4": {"mp4"}, ".m4a": {"mp4"}, ".mov": {"mp4"}, ".webm": {"webm"}, ".pdf": {"pdf"},
    ".tif": {"tif"}, ".tiff": {"tif"}, ".ttf": {"ttf"}, ".otf": {"otf"}, ".woff": {"woff"},
    ".woff2": {"woff2"}, ".usdc": {"usdc"}, ".html": {"html", "text"}, ".htm": {"html", "text"},
}


def magic_problem(path):
    ext = os.path.splitext(path)[1].lower()
    if os.path.getsize(path) == 0:
        return "empty file"
    kind = sniff(path)
    if ext in TEXT_EXT:
        if kind == "html" and ext not in (".html", ".htm"):
            return f"{ext} file is an HTML page (error page saved as asset?)"
        if kind not in ("text", "html"):
            return f"{ext} file holds {kind} bytes"
        return None
    want = EXT_KINDS.get(ext)
    if want is None:
        return None  # unknown extension (.bin buffers etc.): no claim to check
    if kind not in want:
        return f"{ext} file holds {kind} bytes"
    return None


# ---------------------------------------------------------------- Poly Haven
def ph_search(args):
    q = urllib.parse.urlencode({"q": args.query, "t": args.type})
    res = get_json(f"{PH_API}/search?{q}").get("results", [])[: args.limit]
    rows = []
    for r in res:
        slug = r["slug"]
        try:
            info = get_json(f"{PH_API}/info/{slug}")
        except Exception:
            info = {}
        rows.append({
            "slug": slug, "name": info.get("name", slug), "score": r.get("score"),
            "authors": ", ".join(info.get("authors", {}) or {}),
            "polycount": info.get("polycount"), "max_res": info.get("max_resolution"),
            "dimensions_mm": info.get("dimensions"),
            "url": f"https://polyhaven.com/a/{slug}", "thumb": info.get("thumbnail_url"),
        })
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            extra = f" {r['polycount']} tris" if r["polycount"] else ""
            print(f"{r['slug']:<32} {r['name'][:30]:<30}{extra}  by {r['authors']}  {r['url']}")
        print(f"[{len(rows)} results; Poly Haven assets are CC0. Get one: assets.py polyhaven get <slug>]")
    return 0


SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")


def safe_slug(s, what="asset id"):
    """Asset ids become folder names: letters, digits, dot, dash, underscore only (no '..', no separators)."""
    s = str(s or "")
    if not SLUG_RE.match(s) or ".." in s:
        raise SystemExit(f"refusing {what} {s[:60]!r}: use letters, digits, '-', '_' or '.' only")
    return s


def ph_get(args):
    slug = safe_slug(args.slug)
    info = get_json(f"{PH_API}/info/{slug}")
    files = get_json(f"{PH_API}/files/{slug}")
    res = args.res
    out = os.path.join(args.out, slug)
    os.makedirs(out, exist_ok=True)
    wanted = []  # (relpath, url, md5)
    if "hdri" in files:
        fmt = args.format or "hdr"
        node = files["hdri"].get(res, {}).get(fmt)
        if not node:
            raise SystemExit(f"no {res} {fmt} for {slug}; have {sorted(files['hdri'])}")
        wanted.append((os.path.basename(node["url"]), node["url"], node.get("md5")))
    else:
        fmt = args.format or "gltf"
        if fmt in ("gltf", "blend", "fbx", "usd") and fmt in files:
            node = files[fmt].get(res, {}).get(fmt)
            if not node:
                raise SystemExit(f"no {res} {fmt} for {slug}; have {sorted(files[fmt])}")
            wanted.append((os.path.basename(node["url"]), node["url"], node.get("md5")))
            for rel, inc in (node.get("include") or {}).items():
                wanted.append((rel, inc["url"], inc.get("md5")))
        else:  # texture maps
            maps = [m.strip() for m in (args.maps or "Diffuse,nor_gl,Rough,arm").split(",") if m.strip()]
            img = fmt if fmt in ("jpg", "png", "exr") else "jpg"
            for m in maps:
                node = files.get(m, {}).get(res, {}).get(img)
                if node:
                    wanted.append((os.path.basename(node["url"]), node["url"], node.get("md5")))
                else:
                    print(f"  skip map {m}: not available at {res} {img}", file=sys.stderr)
    if not wanted:
        raise SystemExit("nothing to download")
    authors = ", ".join(info.get("authors", {}) or {}) or "Poly Haven"
    entries = []
    for rel, url, md5 in wanted:
        try:  # file names and gltf include paths come from the API: keep them inside the asset folder
            dest = safeio.confine(out, rel)
        except safeio.UnsafeError as e:
            print(f"  skip {str(rel)[:80]!r}: {e}", file=sys.stderr)
            continue
        if not (os.path.exists(dest) and md5 and hashlib.md5(open(dest, "rb").read()).hexdigest() == md5):
            download(url, dest, md5)
        entries.append(entry_for(out, rel, source="polyhaven", title=info.get("name", slug),
                                 source_url=f"https://polyhaven.com/a/{slug}", download_url=url,
                                 author=authors, licence="CC0-1.0",
                                 notes=f"{res} {fmt}; polycount={info.get('polycount')}; "
                                       f"dimensions_mm={info.get('dimensions')}"))
        print(f"  {rel}  {entries[-1]['bytes']:,} B")
    prov = add_provenance(out, entries)
    print(f"OK {slug}: {len(entries)} files in {out}  (provenance: {prov})")
    return 0


# ---------------------------------------------------------------- ambientCG
def acg_search(args):
    params = {"q": args.query, "limit": args.limit, "include": "title,url,tags,downloads"}
    if args.type:
        params["type"] = args.type
    data = get_json(f"{ACG_API}?{urllib.parse.urlencode(params)}")
    rows = []
    for a in data.get("assets", []):
        res = [d["attributes"] for d in a.get("downloads", [])]
        rows.append({"id": a["id"], "title": a.get("title"), "url": a.get("url") or
                     f"https://ambientcg.com/view?id={a['id']}", "downloads": res})
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            print(f"{r['id']:<28} {str(r['title'])[:28]:<28} {','.join(r['downloads'][:6])}  {r['url']}")
        print(f"[{len(rows)} of {data.get('totalResults')} results; ambientCG is CC0. "
              f"Get one: assets.py ambientcg get <id> --res 2K-JPG]")
    return 0


def acg_get(args):
    params = {"id": args.asset_id, "include": "title,url,downloads,type"}
    data = get_json(f"{ACG_API}?{urllib.parse.urlencode(params)}")
    assets = data.get("assets", [])
    if not assets:
        raise SystemExit(f"no ambientCG asset {args.asset_id}")
    a = assets[0]
    dls = a.get("downloads", [])
    pick = [d for d in dls if d["attributes"].lower() == args.res.lower()]
    if not pick:
        raise SystemExit(f"no download {args.res}; have {[d['attributes'] for d in dls]}")
    d = pick[0]
    aid = safe_slug(a["id"], "ambientCG id from the API")
    out = os.path.join(args.out, aid)
    os.makedirs(out, exist_ok=True)
    zname = safeio.safe_name(urllib.parse.urlparse(d["url"]).query.split("=")[-1], default="")
    zpath = os.path.join(out, zname if zname.lower().endswith(".zip") else f"{aid}_{safeio.safe_name(args.res)}.zip")
    download(d["url"], zpath)
    if sniff(zpath) != "zip":
        os.remove(zpath)
        raise SystemExit("download is not a zip (blocked or error page)")
    meta = dict(source="ambientcg", title=a.get("title", a["id"]),
                source_url=a.get("url") or f"https://ambientcg.com/view?id={a['id']}",
                download_url=d["url"], author="ambientCG", licence="CC0-1.0",
                notes=f"{args.res} {a.get('type', '')}")
    entries = []
    if args.keep_zip:
        entries.append(entry_for(out, os.path.basename(zpath), **meta))
    else:
        with zipfile.ZipFile(zpath) as z:
            budget = safeio.MAX_ASSET_BYTES
            for info in z.infolist():
                n = info.filename
                if n.endswith("/") or info.is_dir():
                    continue
                try:  # zip-slip: every member must resolve inside the asset folder
                    dest = safeio.confine(out, n)
                except safeio.UnsafeError as e:
                    print(f"  skip zip member {n[:80]!r}: {e}", file=sys.stderr)
                    continue
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    print(f"  skip zip member {n[:80]!r}: symlink", file=sys.stderr)
                    continue
                budget -= info.file_size
                if budget < 0:
                    raise SystemExit("zip expands past the size cap; not extracting the rest")
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with z.open(info) as src, open(dest, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                entries.append(entry_for(out, os.path.relpath(dest, os.path.realpath(out)), **meta))
        os.remove(zpath)
    for e in entries:
        print(f"  {e['file']}  {e['bytes']:,} B")
    prov = add_provenance(out, entries)
    print(f"OK {a['id']}: {len(entries)} files in {out}  (provenance: {prov})")
    return 0


# ---------------------------------------------------------------- manifest / verify
def load_provenance(root):
    """Map absolute file path -> provenance entry, from every provenance.json under root."""
    index, errors = {}, []
    for dirpath, _, names in os.walk(root):
        if "provenance.json" not in names:
            continue
        p = os.path.join(dirpath, "provenance.json")
        try:
            items = provlib.load(p)
        except Exception as e:
            errors.append(f"{p}: unreadable ({e})")
            continue
        for it in items:
            rel = it.get("file")
            if not rel:
                errors.append(f"{p}: entry without path")
                continue
            index[os.path.normpath(os.path.join(dirpath, rel))] = dict(it, _prov=p)
    return index, errors


def walk_files(root):
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for n in sorted(names):
            if n in META_FILES or n.startswith("."):
                continue
            yield os.path.normpath(os.path.join(dirpath, n))


def check_file(path, entry, allow, strict=False):
    """Return list of problems for one file."""
    probs = []
    m = magic_problem(path)
    if m:
        probs.append(m)
    if entry is None:
        probs.append("no provenance entry")
        return probs
    lic = norm_licence(entry.get("licence") or entry.get("license"))
    if not provlib.is_asset(entry):
        # Something we made: no source page to cite. Needs a maker; a stated licence must still be allowed.
        if not (entry.get("model") or entry.get("provider") or entry.get("owner")):
            probs.append(f"{entry.get('kind') or 'generated'} entry needs a model, provider or owner field")
        if lic and lic != "owned":
            lp = licence_problem(lic, allow)
            if lp:
                probs.append(lp)
        rec = entry.get("sha256")
        if rec and rec != sha256(path):
            probs.append("sha256 changed since it was recorded")
        elif not rec and strict:
            probs.append("no sha256 recorded")
        return probs
    lp = licence_problem(lic, allow)
    if lp:
        probs.append(lp)
    if lic == "owned":
        if not (entry.get("model") or entry.get("owner")):
            probs.append("licence 'owned' needs a model or owner field")
    else:
        url = entry.get("source_url") or ""
        if not re.match(r"^https?://", url):
            probs.append("missing http(s) source_url")
        elif re.search(r"/search\b|[?&](q|query|search|keys)=", url):
            probs.append(f"source_url is a search page, not the asset page: {url}")
    if lic.startswith("CC-BY") and not entry.get("author"):
        probs.append("CC-BY needs an author for the credit line")
    rec = entry.get("sha256")
    if rec and rec != sha256(path):
        probs.append("sha256 changed since it was recorded")
    elif not rec and strict:
        probs.append("no sha256 recorded")
    return probs


def build_manifest(root, allow):
    index, errors = load_provenance(root)
    files, orphans, seen = [], [], {}
    for path in walk_files(root):
        rel = os.path.relpath(path, root)
        e = index.get(path)
        digest = sha256(path)
        row = {"path": rel, "bytes": os.path.getsize(path), "sha256": digest,
               "kind": sniff(path)}
        if e:
            lic = norm_licence(e.get("licence") or e.get("license"))
            row.update({k: e.get(k) for k in ("source", "title", "source_url", "download_url", "author",
                                               "retrieved", "notes", "model", "provider", "prompt", "owner",
                                               "kind") if e.get(k)})
            if provlib.is_asset(e):
                row["licence"] = lic
                row["licence_ok"] = licence_problem(lic, allow) is None
            else:
                row["licence"] = lic or "made (see model)"
                row["licence_ok"] = not lic or lic == "owned" or licence_problem(lic, allow) is None
        else:
            orphans.append(rel)
        if digest in seen:
            row["duplicate_of"] = seen[digest]
        else:
            seen[digest] = rel
        files.append(row)
    missing = [os.path.relpath(p, root) for p in index if not os.path.exists(p)]
    return {"schema": "no-slop-manifest/1", "root": os.path.abspath(root), "generated": today(),
            "allow": allow, "files": files, "orphans": orphans,
            "missing_from_disk": missing, "provenance_errors": errors}


def write_licenses_md(root, man):
    rows = [f for f in man["files"] if f.get("licence")]
    by = [f for f in rows if f["licence"].startswith("CC-BY")]
    lines = ["# Licences and credits", "",
             f"Generated {man['generated']} by assets.py manifest. One row per file; sha256 in manifest.json.", ""]
    if by:
        lines += ["## Credits (CC BY: must ship with the work)", ""]
        seen = set()
        for f in by:
            key = (f.get("title"), f.get("author"), f.get("source_url"))
            if key in seen:
                continue
            seen.add(key)
            lines.append(f"- \"{f.get('title') or f['path']}\" by {f.get('author')}, {f['licence']}, "
                         f"{f.get('source_url')}")
        lines.append("")
    lines += ["## All files", "", "| File | Licence | Author | Source | sha256 |", "|---|---|---|---|---|"]
    for f in man["files"]:
        lines.append(f"| {f['path']} | {f.get('licence', 'NONE')} | {f.get('author') or f.get('model') or ''} | "
                     f"{f.get('source_url') or ''} | {f['sha256'][:12]} |")
    if man["orphans"]:
        lines += ["", "## Orphans (no provenance: do not ship)", ""] + [f"- {o}" for o in man["orphans"]]
    path = os.path.join(root, "LICENSES.md")
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def cmd_manifest(args):
    allow = DEFAULT_ALLOW + [a for a in (args.allow or "").split(",") if a]
    man = build_manifest(args.dir, allow)
    mp = os.path.join(args.dir, "manifest.json")
    with open(mp, "w") as f:
        json.dump(man, f, indent=2)
    lp = write_licenses_md(args.dir, man)
    lic_count = {}
    for f in man["files"]:
        lic_count[f.get("licence", "NONE")] = lic_count.get(f.get("licence", "NONE"), 0) + 1
    print(f"{len(man['files'])} files  licences={lic_count}  orphans={len(man['orphans'])}  "
          f"duplicates={sum(1 for f in man['files'] if 'duplicate_of' in f)}")
    print(f"wrote {mp}\nwrote {lp}")
    return 0


def cmd_verify(args):
    allow = DEFAULT_ALLOW + [a for a in (args.allow or "").split(",") if a]
    index, errors = load_provenance(args.dir)
    fails = list(errors)
    n = 0
    for path in walk_files(args.dir):
        n += 1
        for p in check_file(path, index.get(path), allow, args.strict):
            fails.append(f"{os.path.relpath(path, args.dir)}: {p}")
    for p in index:
        if not os.path.exists(p):
            fails.append(f"{os.path.relpath(p, args.dir)}: listed in {index[p]['_prov']} but missing on disk")
    if fails:
        print(f"FAIL  {len(fails)} problem(s) in {n} files")
        for f in fails:
            print("  -", f)
        return 1
    print(f"PASS  {n} files, every one with provenance, an allowed licence and matching bytes")
    return 0


# ---------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    ph = sub.add_parser("polyhaven", help="Poly Haven HDRIs, textures, models (CC0)")
    phs = ph.add_subparsers(dest="action", required=True)
    s = phs.add_parser("search")
    s.add_argument("query")
    s.add_argument("--type", default="hdris", choices=["hdris", "textures", "models"])
    s.add_argument("--limit", type=int, default=12)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=ph_search)
    g = phs.add_parser("get")
    g.add_argument("slug")
    g.add_argument("--res", default="1k", help="1k, 2k, 4k, 8k (HDRIs go to 16k+)")
    g.add_argument("--format", help="hdr|exr for HDRIs; gltf|blend|fbx|usd for models; jpg|png|exr maps")
    g.add_argument("--maps", help="texture maps, default Diffuse,nor_gl,Rough,arm")
    g.add_argument("--out", default="assets")
    g.set_defaults(fn=ph_get)

    ac = sub.add_parser("ambientcg", help="ambientCG materials, HDRIs, models (CC0)")
    acs = ac.add_subparsers(dest="action", required=True)
    s = acs.add_parser("search")
    s.add_argument("query")
    s.add_argument("--type", help="material, hdri, 3d-model, decal, atlas, substance, terrain, plain-image")
    s.add_argument("--limit", type=int, default=12)
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=acg_search)
    g = acs.add_parser("get")
    g.add_argument("asset_id")
    g.add_argument("--res", default="1K-JPG", help="e.g. 1K-JPG, 2K-PNG for materials; 1K, 2K for HDRIs")
    g.add_argument("--out", default="assets")
    g.add_argument("--keep-zip", action="store_true")
    g.set_defaults(fn=acg_get)

    m = sub.add_parser("manifest", help="sha256 + licence table + LICENSES.md for a folder")
    m.add_argument("dir")
    m.add_argument("--allow", help="extra licences to allow, comma-separated")
    m.set_defaults(fn=cmd_manifest)
    v = sub.add_parser("verify", help="exit 1 on any licence/provenance/bytes problem")
    v.add_argument("dir")
    v.add_argument("--allow", help="extra licences to allow, comma-separated")
    v.add_argument("--strict", action="store_true", help="also require a recorded sha256")
    v.set_defaults(fn=cmd_verify)

    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} from {e.url}", file=sys.stderr)
        return 2
    except urllib.error.URLError as e:
        print(f"network error: {e.reason}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
