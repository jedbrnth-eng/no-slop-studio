#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""provenance: the ledger that proves where a generated asset came from.

Every generated, downloaded or rendered file gets an entry in a `provenance.json` in the SAME folder as
the file (qa_gate.py --sold looks there). One format for every writer (gen_image.py, assets.py,
meshy.py, blender_render.py, this tool): a JSON list of objects. Required: `file` (path relative to the
folder holding provenance.json) and `sha256` (hex of the raw bytes). Optional: kind (generated | edit |
upscale | synthetic-ref | asset | render | manual), model, provider, date, prompt, refs, licence,
source_url, author, title, notes, derived_from, settings, and any other key.

  {"file": "hero_01.png", "sha256": "<hex>", "kind": "generated", "model": "flux.1-dev", "provider": "nvidia",
   "date": "2026-12-11T10:22:03+07:00", "prompt": "...", "refs": ["refs/03.jpg"]}
  {"file": "textures/oak_diff_1k.jpg", "sha256": "<hex>", "kind": "asset", "licence": "CC0-1.0",
   "source_url": "https://polyhaven.com/a/oak", "author": "Rob Tuytel"}

Readers also accept the older {"schema": ..., "items": [{"path": ...}]} shape and treat `path` as `file`.

  uv run scripts/provenance.py add out/hero_01.png --model flux.1-dev --provider nvidia --prompt-file p.txt --ref refs/03.jpg
  uv run scripts/provenance.py verify out/            exit 1 if any entry's hash no longer matches, or a file is missing
  uv run scripts/provenance.py verify out/ --strict   also fail on images in the folder with no entry
  uv run scripts/provenance.py show out/              one line per entry

Why the hash is of the RAW output: any edit (crop, upscale, colour grade) is a new file that needs its own entry
with `--derived-from <raw file>`. That chain is what you show a store, a printer or a client who asks.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime

LEDGER = "provenance.json"
IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".glb", ".gltf", ".mp4", ".mov", ".webm", ".wav", ".mp3"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def now_iso():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def normalise(data):
    """Any ledger shape -> list of entries keyed by `file`. Accepts the legacy {"items": [{"path": ...}]}."""
    if isinstance(data, dict):
        data = data.get("items", [])
    if not isinstance(data, list):
        raise ValueError("provenance ledger is not a JSON list")
    out = []
    for it in data:
        if not isinstance(it, dict):
            continue
        if "file" not in it and it.get("path"):
            it = dict(it)
            it["file"] = it.pop("path")
        out.append(it)
    return out


def is_asset(entry):
    """Third-party download (needs licence + source_url) vs. something we made (needs model/provider)."""
    kind = entry.get("kind")
    if kind:
        return kind == "asset"
    return not entry.get("model") and bool(entry.get("source_url") or entry.get("licence") or entry.get("source"))


def required_keys(entry):
    if is_asset(entry):
        return ("licence", "source_url")
    if entry.get("kind") == "render":
        return ("model", "provider", "date")
    if entry.get("kind") == "manual":
        return ()
    return ("model", "provider", "date", "prompt")


def load(ledger_path):
    """Return the ledger as a list of entries keyed by `file` (legacy shapes normalised)."""
    if not os.path.exists(ledger_path):
        return []
    with open(ledger_path, encoding="utf-8") as fh:
        txt = fh.read().strip()
    if not txt:
        return []
    try:
        return normalise(json.loads(txt))
    except ValueError as e:
        raise ValueError("%s: %s" % (ledger_path, e))


def save(ledger_path, items):
    tmp = ledger_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(items, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, ledger_path)  # atomic: a crash never leaves half a ledger


def make_entry(file_path, model, provider, prompt, refs=None, date=None, sha=None, **extra):
    entry = {
        "file": os.path.basename(file_path),
        "sha256": sha or sha256_file(file_path),
        "model": model,
        "provider": provider,
        "date": date or now_iso(),
        "prompt": prompt,
        "refs": list(refs or []),
    }
    for k, v in extra.items():
        if v is not None:
            entry[k] = v
    return entry


def _rel_key(f):
    """'./a/b.png', 'a//b.png' and 'a/b.png' name the same ledger-relative file."""
    return os.path.normpath(str(f or "")).replace(os.sep, "/") if f else ""


def append(file_path, entry, ledger_dir=None):
    """Add an entry to <dir of file>/provenance.json, replacing any entry for the same file (matched on the
    ledger-relative path, whatever its hash: a re-added, edited file must not leave a stale entry behind)."""
    ledger_path = os.path.join(ledger_dir or os.path.dirname(os.path.abspath(file_path)), LEDGER)
    items = load(ledger_path)
    key = _rel_key(entry["file"])
    items = [it for it in items if _rel_key(it.get("file")) != key]
    items.append(entry)
    save(ledger_path, items)
    return ledger_path


def upsert(folder, entries):
    """Write entries into <folder>/provenance.json, replacing older entries for the same `file`.
    Converts a legacy {schema, items} ledger to the list format on the way. Returns the ledger path."""
    ledger_path = os.path.join(folder, LEDGER)
    names = {_rel_key(e["file"]) for e in entries}
    items = [it for it in load(ledger_path) if _rel_key(it.get("file")) not in names] + list(entries)
    save(ledger_path, items)
    return ledger_path


def ledgers_under(target):
    if os.path.isfile(target):
        if os.path.basename(target) == LEDGER:
            return [target]
        return [os.path.join(os.path.dirname(os.path.abspath(target)), LEDGER)]
    found = []
    for root, _dirs, names in os.walk(target):
        if LEDGER in names:
            found.append(os.path.join(root, LEDGER))
    return sorted(found)


def verify(target, strict=False):
    """Return (rows, ok). rows: (status, ledger_dir, file, detail)."""
    rows, ok = [], True
    ledgers = ledgers_under(target)
    if not ledgers:
        return [("FAIL", target, "-", "no provenance.json found")], False
    only = os.path.basename(target) if os.path.isfile(target) and os.path.basename(target) != LEDGER else None
    for lp in ledgers:
        base = os.path.dirname(lp)
        try:
            items = load(lp)
        except Exception as e:
            rows.append(("FAIL", base, LEDGER, "unreadable: %s" % e))
            ok = False
            continue
        seen = set()
        for it in items:
            f = it.get("file")
            if only and f != only:
                continue
            missing = [k for k in ("sha256",) + required_keys(it) if it.get(k) in (None, "")]
            path = os.path.join(base, f or "")
            if not f or not os.path.exists(path):
                rows.append(("FAIL", base, f or "?", "file missing"))
                ok = False
                continue
            seen.add(f)
            got = sha256_file(path)
            if got != it.get("sha256"):
                rows.append(("FAIL", base, f, "sha256 mismatch: file %s.. ledger %s.." % (got[:12], str(it.get("sha256"))[:12])))
                ok = False
            elif missing:
                rows.append(("WARN", base, f, "hash ok; missing keys: %s" % ", ".join(missing)))
            else:
                what = ("%s %s" % (it.get("licence"), it.get("source_url")) if is_asset(it)
                        else "%s/%s" % (it.get("provider"), it.get("model")))
                rows.append(("PASS", base, f, "sha256 %s.. %s" % (got[:12], what)))
        if only and only not in seen:
            rows.append(("FAIL", base, only, "no entry for this file"))
            ok = False
        if strict and not only:
            for n in sorted(os.listdir(base)):
                if os.path.splitext(n)[1].lower() in IMG_EXTS and n not in seen:
                    rows.append(("FAIL", base, n, "asset has no provenance entry"))
                    ok = False
    return rows, ok


def cmd_add(a):
    prompt = a.prompt
    if a.prompt_file:
        with open(a.prompt_file, encoding="utf-8") as fh:
            prompt = fh.read().strip()
    if prompt is None:
        sys.exit("provenance add: give --prompt or --prompt-file (write 'n/a' for non-generated edits)")
    extra = {"kind": a.kind, "derived_from": a.derived_from, "notes": a.notes, "licence": a.licence}
    entry = make_entry(a.file, a.model, a.provider, prompt, refs=a.ref, date=a.date, **extra)
    lp = append(a.file, entry)
    print("added %s sha256=%s.. -> %s" % (entry["file"], entry["sha256"][:12], lp))


def cmd_verify(a):
    rows, ok = verify(a.target, strict=a.strict)
    for st, base, f, detail in rows:
        print("%-4s  %s  %s" % (st, os.path.join(os.path.relpath(base), f), detail))
    print("provenance: %s (%d checked)" % ("OK" if ok else "FAIL", len(rows)))
    return 0 if ok else 1


def cmd_show(a):
    for lp in ledgers_under(a.target):
        items = load(lp)
        print("# %s (%d entries)" % (os.path.relpath(lp), len(items)))
        for it in items:
            p = (it.get("prompt") or "").replace("\n", " ")
            print("  %-28s %-8s %-24s %s  %s" % (it.get("file"), it.get("provider"), it.get("model"),
                                                 (it.get("date") or "")[:10], p[:70] + ("..." if len(p) > 70 else "")))
            if a.full:
                print(json.dumps(it, indent=2, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add", help="record a file")
    p.add_argument("file")
    p.add_argument("--model", required=True)
    p.add_argument("--provider", required=True, help="nvidia, gemini, openai, fal, hf, mflux, comfyui, manual...")
    p.add_argument("--prompt")
    p.add_argument("--prompt-file")
    p.add_argument("--ref", action="append", default=[], help="input reference image (repeatable)")
    p.add_argument("--date", help="ISO date; default now")
    p.add_argument("--kind", default="generated", help="generated | edit | upscale | synthetic-ref | manual")
    p.add_argument("--derived-from", help="raw file this one was edited/upscaled from")
    p.add_argument("--licence", help="model output licence/terms note")
    p.add_argument("--notes")
    p = sub.add_parser("verify", help="check sha256 of every entry")
    p.add_argument("target", help="file, folder or provenance.json")
    p.add_argument("--strict", action="store_true", help="also FAIL on assets without an entry")
    p = sub.add_parser("show", help="list entries")
    p.add_argument("target")
    p.add_argument("--full", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "add":
        return cmd_add(a) or 0
    if a.cmd == "verify":
        return cmd_verify(a)
    return cmd_show(a)


if __name__ == "__main__":
    sys.exit(main())
