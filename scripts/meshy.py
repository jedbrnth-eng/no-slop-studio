# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Meshy REST client (API v2) with a spend gate. Stdlib only.

  meshy.py text3d "<prompt>" [options] [--yes-spend] [--wait] [--download DIR]
  meshy.py image3d <image|url> [<image2> ... up to 4] [options] [--yes-spend] [--wait] [--download DIR]
  meshy.py status <task_id> [--wait]                 (free, needs the key)
  meshy.py download <task_id> --out DIR [--format glb] (free, needs the key)
  meshy.py balance                                     (free, needs the key)
  meshy.py community [<post-url-or-id>]              (prints the community-library route; no network)
  meshy.py estimate ...                                (same options as text3d/image3d, never spends)

Spending: text3d and image3d are DRY-RUN by default. They validate the options, print the exact
request (image data elided) and the credit estimate, and exit 0. Nothing is sent until you add
--yes-spend, and even then the call is refused when the estimate is above --max-credits (default 60).
Key: read from MESHY_API_KEY only, never printed, logged or written. Keys are made at
https://www.meshy.ai/developers/keys and the API needs a Pro plan or higher.

Facts checked against docs.meshy.ai on 2026-12-10 (re-check https://docs.meshy.ai/api/pricing.md
and https://docs.meshy.ai/api/v2/llms.txt if a 400 says otherwise):
  base https://api.meshy.ai/openapi/v2 ; header Authorization: Bearer <key>
  POST /text-to-3d, /image-to-3d, /multi-image-to-3d -> 202 + task object (id, status PENDING)
  GET /tasks/{id} (poll, honour Retry-After, stop on SUCCEEDED/FAILED/CANCELED) ; GET /balance
  results in output.model_urls / output.thumbnail_url ; signed links die 3 days after finish
  ai_model: latest (= meshy-7.5), meshy-7.5, meshy-7.1, meshy-6, meshy-6-lite,
            meshy-t2.5 / meshy-t2 (Smart Topology, triangles, target_polycount), meshy-t3-preview (quads)
  texture_model (required when textured): meshy-7 (PBR, 2k/4k/8k, text prompt), meshy-n1 (2K colour
            from images only), meshy-6-lite (2K)
Option names mirror the API fields; run `meshy.py text3d --help` for the list.
"""
import argparse
import base64
import datetime as _dt
import hashlib
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import provenance as provlib  # noqa: E402  (same folder; one ledger format for every script)
import safeio  # noqa: E402  (same folder; stdlib only)

API = "https://api.meshy.ai/openapi/v2"
UA = "no-slop-studio-meshy/1.0"
PRICING_CHECKED = "2026-12-10"

STANDARD = {"latest": "meshy-7.5", "meshy-standard-latest": "meshy-7.5", "meshy-7.5": "meshy-7.5",
            "meshy-7.1": "meshy-7.1", "meshy-7": "meshy-7.1", "meshy-6": "meshy-6", "meshy-6-lite": "meshy-6-lite"}
SMART = {"meshy-t2.5": "meshy-t2.5", "meshy-smart-topology-latest": "meshy-t2.5", "meshy-t2": "meshy-t2",
         "meshy-t3-preview": "meshy-t3-preview"}
ALL_MODELS = {**STANDARD, **SMART}
MESH_ONLY = {"meshy-7.5": 20, "meshy-7.1": 20, "meshy-6": 20, "meshy-6-lite": 5,
             "meshy-t2": 5, "meshy-t2.5": 5, "meshy-t3-preview": 10}
POLY_RANGE = {"meshy-t2.5": (100, 30000), "meshy-t2": (100, 15000), "meshy-t3-preview": (100, 15000)}
MULTI_OK = {"meshy-7.5", "meshy-7.1", "meshy-6", "meshy-6-lite"}


# ---------------------------------------------------------------- estimate + validation
def resolve(ai_model):
    if ai_model not in ALL_MODELS:
        raise SystemExit(f"unknown --ai-model {ai_model}; use one of {sorted(ALL_MODELS)}")
    return ALL_MODELS[ai_model]


def validate_and_price(kind, a, n_images=1):
    """Return (credits, notes). Raise SystemExit on a combination the API rejects with 400."""
    m = resolve(a.ai_model)
    notes = [f"ai_model {a.ai_model} -> {m}"]
    if kind == "multi" and m not in MULTI_OK:
        raise SystemExit(f"multi-image-to-3d takes {sorted(MULTI_OK)}, not {m}")
    if kind == "text" and len(a.prompt) > 800:
        raise SystemExit(f"prompt is {len(a.prompt)} chars; the API limit is 800")
    credits = MESH_ONLY[m]
    textured = not a.no_texture
    if textured:
        tm = a.texture_model
        if not tm:
            raise SystemExit("a textured model needs --texture-model (meshy-7, meshy-n1 or meshy-6-lite)")
        if kind == "multi" and tm not in ("meshy-7", "meshy-n1"):
            raise SystemExit("multi-image-to-3d textures with meshy-7 or meshy-n1 only")
        if tm != "meshy-7" and a.texture_res != "2k":
            raise SystemExit(f"{tm} makes 2K textures only; 4k/8k need meshy-7")
        if tm == "meshy-n1" and a.pbr:
            raise SystemExit("meshy-n1 has no PBR maps (enable_pbr returns 400)")
        if tm == "meshy-n1" and a.texture_prompt:
            raise SystemExit("meshy-n1 takes no texture prompt (reference images only)")
        if tm == "meshy-n1" and m == "meshy-t3-preview" and a.topology != "triangle":
            raise SystemExit("meshy-n1 can't texture a quad mesh; add --topology triangle")
        if kind == "text" and tm == "meshy-n1" and m in ("meshy-6", "meshy-6-lite") and not a.texture_image:
            raise SystemExit("meshy-n1 with meshy-6/6-lite on text-to-3d needs --texture-image")
        if a.texture_prompt and a.texture_image:
            raise SystemExit("send --texture-prompt or --texture-image, not both (parameters_conflict)")
        credits += 15 if a.texture_res == "8k" else 10
        notes.append(f"texture {tm} {a.texture_res}{' + PBR' if a.pbr else ''}")
    else:
        notes.append("mesh only (no texture)")
    if a.geometry and a.geometry != "standard":
        if m not in ("meshy-7.5", "meshy-7.1"):
            raise SystemExit("--geometry 2k/4k (Ultra) needs meshy-7.5, meshy-7.1 or latest")
        if kind == "multi" and a.geometry == "4k" and m != "meshy-7.5":
            raise SystemExit("multi-image 4k geometry needs meshy-7.5 / latest")
        credits += 5
        notes.append(f"Ultra geometry {a.geometry} (+5; a 4k mesh can reach ~10M faces)")
    if a.low_poly:
        if m != "meshy-7.5":
            raise SystemExit("--low-poly needs meshy-7.5 / latest")
        if textured and a.texture_model != "meshy-7":
            raise SystemExit("--low-poly on a textured request needs --texture-model meshy-7")
        credits += 10
        notes.append("low-poly companion with UVs + normal map (+10, refunded if it fails)")
    if a.polycount:
        if m in POLY_RANGE:
            lo, hi = POLY_RANGE[m]
            if m == "meshy-t3-preview" and a.topology == "triangle":
                lo, hi = 100, 30000
        elif a.remesh:
            lo, hi = 100, 300000
        else:
            raise SystemExit("--polycount needs a Smart Topology model (meshy-t2.5/t2/t3-preview) or --remesh")
        if not lo <= a.polycount <= hi:
            raise SystemExit(f"--polycount {a.polycount} outside {lo}-{hi} for {m}")
    if a.topology == "quad" and m in ("meshy-t2", "meshy-t2.5"):
        raise SystemExit("meshy-t2/t2.5 make triangles only (topology quad returns 400)")
    if m == "meshy-t3-preview" and a.topology != "triangle":
        notes.append("quad mesh: add obj or fbx to --formats to keep the quads (GLB stores triangles)")
    return credits, notes


def build_body(kind, a, images):
    body = {"ai_model": a.ai_model}
    if kind == "text":
        body["prompt"] = a.prompt
    elif kind == "image":
        body["image_url"] = images[0]
    else:
        body["image_urls"] = images
    if a.no_texture:
        body["should_texture"] = False
    else:
        body["texture_model"] = a.texture_model
        if a.pbr:
            body["enable_pbr"] = True
        if a.texture_res != "2k":
            body["texture_resolution"] = a.texture_res
        if a.texture_prompt:
            body["texture_prompt"] = a.texture_prompt
        if a.texture_image:
            body["texture_image_url"] = to_url(a.texture_image)
    if a.formats:
        body["target_formats"] = [f.strip() for f in a.formats.split(",") if f.strip()]
    if a.geometry and a.geometry != "standard":
        body["geometry_resolution"] = a.geometry
    if a.polycount:
        body["target_polycount"] = a.polycount
    if a.remesh:
        body["should_remesh"] = True
    if a.topology:
        body["topology"] = a.topology
    if a.pose:
        body["pose_mode"] = a.pose
    if a.auto_size:
        body["auto_size"] = True
        body["origin_at"] = "bottom"
    if a.low_poly:
        body["add_low_poly"] = True
    if a.multi_view_thumbnails:
        body["multi_view_thumbnails"] = True
    return body


def to_url(src):
    if re.match(r"^(https?://|data:)", src):
        return src
    if not os.path.exists(src):
        raise SystemExit(f"no such image: {src}")
    ext = os.path.splitext(src)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        raise SystemExit(f"{src}: Meshy takes JPG, PNG or WebP")
    size = os.path.getsize(src)
    if size > 20 * 1024 * 1024:
        raise SystemExit(f"{src}: {size / 1e6:.1f} MB is over the 20 MB limit")
    mime = mimetypes.guess_type(src)[0] or "image/png"
    with open(src, "rb") as f:
        return f"data:{mime};base64,{base64.b64encode(f.read()).decode()}"


def redact(body):
    def short(v):
        return (v[:40] + f"...<{len(v)} chars>") if isinstance(v, str) and v.startswith("data:") else v
    out = {}
    for k, v in body.items():
        out[k] = [short(x) for x in v] if isinstance(v, list) else short(v)
    return out


# ---------------------------------------------------------------- HTTP
def key():
    k = os.environ.get("MESHY_API_KEY", "").strip()
    if not k:
        raise SystemExit("MESHY_API_KEY is not set. Create a key at https://www.meshy.ai/developers/keys "
                         "(Pro plan or higher) and export it in the environment; never paste it in chat.")
    return k


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {key()}", "User-Agent": UA,
                                          "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with safeio.urlopen(req, timeout=120) as r:
            return json.loads(safeio.read_capped(r).decode() or "{}"), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode())
        except Exception:
            err = {}
        hint = {401: "key missing or invalid", 402: "not enough credits, a credit limit, or the free plan",
                403: "moderation or IP allowlist", 404: "unknown task or route", 429: "rate or concurrency limit"}
        raise SystemExit(f"HTTP {e.code} ({hint.get(e.code, 'error')}): {err.get('code')} {err.get('message', '')}")


def wait(task_id, timeout):
    t0, delay = time.time(), 5
    while True:
        task, hdr = call("GET", f"/tasks/{task_id}")
        st = task.get("status")
        print(f"  {st} {task.get('progress', 0)}%", flush=True)
        if st in ("SUCCEEDED", "FAILED", "CANCELED"):
            return task
        if time.time() - t0 > timeout:
            print(f"  still {st} after {timeout}s; the task keeps running. Poll again: meshy.py status {task_id} --wait")
            return task
        try:
            delay = int(hdr.get("Retry-After", delay))
        except ValueError:
            pass
        time.sleep(max(2, min(delay, 30)))


# ---------------------------------------------------------------- commands
def cmd_create(kind_hint, a):
    images = [to_url(x) for x in getattr(a, "images", [])] if kind_hint == "image" else []
    kind = "text" if kind_hint == "text" else ("multi" if len(images) > 1 else "image")
    if kind == "multi" and len(images) > 4:
        raise SystemExit("multi-image-to-3d takes 1-4 images (front view first)")
    credits, notes = validate_and_price(kind, a, len(images))
    endpoint = {"text": "/text-to-3d", "image": "/image-to-3d", "multi": "/multi-image-to-3d"}[kind]
    body = build_body(kind, a, images)
    print(f"POST {API}{endpoint}")
    print(json.dumps(redact(body), indent=2))
    print(f"ESTIMATE: {credits} credits ({'; '.join(notes)}). Prices checked {PRICING_CHECKED}; "
          f"see https://docs.meshy.ai/api/pricing")
    print(f"MESHY_API_KEY: {'set' if os.environ.get('MESHY_API_KEY') else 'NOT set'}")
    if not a.yes_spend or a.cmd == "estimate":
        print("DRY RUN: nothing sent. Check the free routes first (asset libraries, Meshy community), "
              "then re-run with --yes-spend.")
        return 0
    if credits > a.max_credits:
        raise SystemExit(f"refused: estimate {credits} > --max-credits {a.max_credits}. Raise it only with the owner's yes.")
    task, hdr = call("POST", endpoint, body)
    tid = task.get("id") or task.get("result")
    print(f"CREATED task {tid} status={task.get('status')} (Retry-After {hdr.get('Retry-After', '?')} s)")
    print("If this call timed out or 5xx'd, list recent tasks before retrying; a resend bills again.")
    log_spend(a, tid, kind, credits, body)
    if a.wait or a.download:
        task = wait(tid, a.timeout)
        if task.get("status") == "SUCCEEDED" and a.download:
            return fetch(task, a.download, a.format, a)
        if task.get("status") == "FAILED":
            print("FAILED:", json.dumps(task.get("task_error"), indent=2))
            return 1
    return 0


def log_spend(a, tid, kind, credits, body):
    path = os.path.join(a.ledger_dir, "meshy_ledger.jsonl")
    os.makedirs(a.ledger_dir, exist_ok=True)
    row = {"time": _dt.datetime.now(_dt.timezone.utc).isoformat(), "task_id": tid, "kind": kind,
           "estimate_credits": credits, "request": redact(body)}
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")
    print(f"ledger: {path}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def fetch(task, out, fmt, a=None):
    tid = safeio.safe_name(task["id"], default="task")  # the API's id becomes a folder name
    fmt = re.sub(r"[^a-z0-9]", "", str(fmt).lower())[:8] or "glb"
    output = task.get("output") or {}
    urls = output.get("model_urls") or {}
    if fmt not in urls:
        raise SystemExit(f"task has no {fmt}; it has {sorted(urls)} (meshy convert costs 1 credit)")
    folder = os.path.join(out, tid)
    os.makedirs(folder, exist_ok=True)
    files = [(f"model.{fmt}", urls[fmt])]
    if output.get("thumbnail_url"):
        files.append(("thumbnail.png", output["thumbnail_url"]))
    entries = []
    inp = task.get("input") or {}
    for name, url in files:
        dest = os.path.join(folder, name)
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with safeio.urlopen(req, timeout=600) as r, open(dest, "wb") as f:
                safeio.copy_capped(r, f, safeio.MAX_ASSET_BYTES)
        except BaseException:
            if os.path.exists(dest):
                os.remove(dest)
            raise
        entries.append({"file": name, "sha256": sha256(dest), "bytes": os.path.getsize(dest),
                        "kind": "generated", "provider": "meshy", "source": "meshy-api", "task_id": tid, "task_type": task.get("type"),
                        "model": inp.get("ai_model"), "texture_model": inp.get("texture_model"),
                        "prompt": inp.get("prompt") or inp.get("texture_prompt"),
                        "licence": "owned",
                        "notes": "Meshy paid-plan generation: owned by the account holder while unpublished "
                                 "(free-plan output is CC-BY-4.0 credit Meshy). Signed URL expired 3 days after finish.",
                        "date": provlib.now_iso(),
                        "retrieved": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")})
        print(f"  {dest}  {entries[-1]['bytes']:,} B")
    prov = provlib.upsert(folder, entries)  # shared list format (provenance.py)
    fc = output.get("face_count")
    print(f"OK {tid}: {len(entries)} files, face_count={fc}; provenance {prov}")
    print("Next: blender -b --factory-startup -P scripts/blender_render.py -- --model "
          f"{os.path.join(folder, 'model.' + fmt)} --out <dir> --clay   (form review before anything else)")
    return 0


def cmd_status(a):
    task = wait(a.task_id, a.timeout) if a.wait else call("GET", f"/tasks/{a.task_id}")[0]
    show = {k: task.get(k) for k in ("id", "type", "status", "progress", "created_at", "finished_at", "expires_at")}
    out = task.get("output") or {}
    show["formats"] = sorted((out.get("model_urls") or {}).keys())
    show["face_count"] = out.get("face_count")
    show["task_error"] = task.get("task_error")
    print(json.dumps(show, indent=2))
    return 0


def cmd_download(a):
    task, _ = call("GET", f"/tasks/{a.task_id}")
    if task.get("status") != "SUCCEEDED":
        raise SystemExit(f"task is {task.get('status')}; wait for SUCCEEDED")
    return fetch(task, a.out, a.format)


def cmd_balance(a):
    b, _ = call("GET", "/balance")
    print(json.dumps({k: b.get(k) for k in ("balance", "monthly_credits", "permanent_credits", "monthly_resets_at")}, indent=2))
    return 0


COMMUNITY = """Meshy community library: the free route, check it BEFORE generating.

Licence  Community posts are CC0 per Meshy's Terms (checked 2026-12-10 on meshy.ai/free-3d-models).
         CC0 covers only the publisher's rights: no third-party characters, brands or trademarks.
         Reject or clean anything that resembles a real product, logo or person.
Access   Browsing is open. Downloading needs a Meshy account: free plans get a limited number of
         community downloads a month, Pro and above are unlimited. Downloads spend no credits.
Search   https://www.meshy.ai/free-3d-models   https://www.meshy.ai/tags/<tag>   (single lowercase tags work
         better than free text: chair, lamp, bottle, robot, car...)
Pages    https://www.meshy.ai/3d-models/<id>  (redirects to)  https://www.meshy.ai/posts/<postId>
How      Use the USER'S OWN logged-in browser (the one they already use for meshy.ai). Open the post,
         press the viewer's Download button, pick GLB in the format menu (it remembers the last choice,
         which may be FBX), wait for the file in the downloads folder, move it into the job folder.
Never    decrypt the in-page preview (model.meshy), read or copy the session token/cookies, bulk-scrape
         the account, or drive a browser profile that is not the user's own. Cloudflare blocks shell
         access to the web API; that is a signal to use the browser, not to work around it.
Log      For each model, append to <slot>/provenance.json:
         {"file": "model.glb", "sha256": "<sha256 of the file>", "kind": "asset", "source": "meshy-community", "source_url": "https://www.meshy.ai/posts/<postId>",
          "author": "<nickname>", "licence": "CC0-1.0", "title": "<post title>", "notes": "faces=<n>"}
         then run: assets.py manifest <dir> && assets.py verify <dir>
Then     raw community GLBs run 0.1-3M faces and 20-90 MB: render a --clay check, decimate to budget
         (--max-tris), cap textures (--max-tex 2048), and check faces at full size for any human."""


def cmd_community(a):
    print(COMMUNITY)
    if a.ref:
        m = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})", a.ref)
        rid = m.group(1) if m else a.ref.rstrip("/").split("/")[-1]
        print(f"\nThis model: https://www.meshy.ai/posts/{rid}  (or /3d-models/{rid})")
    return 0


# ---------------------------------------------------------------- CLI
def add_gen_opts(p):
    p.add_argument("--ai-model", default="latest", help="latest (=meshy-7.5), meshy-7.1, meshy-6, meshy-6-lite, "
                   "meshy-t2.5, meshy-t2, meshy-t3-preview")
    p.add_argument("--texture-model", default="meshy-7", help="meshy-7 | meshy-n1 | meshy-6-lite")
    p.add_argument("--no-texture", action="store_true", help="mesh only (cheaper; check form first)")
    p.add_argument("--pbr", action="store_true", help="metallic/roughness/normal maps (meshy-7)")
    p.add_argument("--texture-res", default="2k", choices=["2k", "4k", "8k"])
    p.add_argument("--texture-prompt")
    p.add_argument("--texture-image")
    p.add_argument("--formats", help="glb,fbx,obj,usdz,stl,3mf (fixed at creation)")
    p.add_argument("--geometry", choices=["standard", "2k", "4k"], default="standard")
    p.add_argument("--polycount", type=int, help="target_polycount (Smart Topology or --remesh)")
    p.add_argument("--remesh", action="store_true")
    p.add_argument("--topology", choices=["triangle", "quad"])
    p.add_argument("--pose", choices=["a-pose", "t-pose"], help="characters to rig: a-pose or t-pose")
    p.add_argument("--auto-size", action="store_true", help="estimate real height, origin at bottom")
    p.add_argument("--low-poly", action="store_true", help="add_low_poly companion (meshy-7.5, +10)")
    p.add_argument("--multi-view-thumbnails", action="store_true")
    p.add_argument("--yes-spend", action="store_true", help="actually send the paid request")
    p.add_argument("--max-credits", type=int, default=60)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--timeout", type=int, default=900)
    p.add_argument("--download", metavar="DIR")
    p.add_argument("--format", default="glb")
    p.add_argument("--ledger-dir", default=".")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("text3d", help="text to 3D (dry run unless --yes-spend)")
    t.add_argument("prompt")
    add_gen_opts(t)
    i = sub.add_parser("image3d", help="image (or 2-4 views) to 3D (dry run unless --yes-spend)")
    i.add_argument("images", nargs="+")
    add_gen_opts(i)
    e = sub.add_parser("estimate", help="price a request; never sends")
    e.add_argument("source", nargs="+", help="a prompt, or image paths/URLs")
    add_gen_opts(e)
    s = sub.add_parser("status")
    s.add_argument("task_id")
    s.add_argument("--wait", action="store_true")
    s.add_argument("--timeout", type=int, default=900)
    d = sub.add_parser("download")
    d.add_argument("task_id")
    d.add_argument("--out", required=True)
    d.add_argument("--format", default="glb")
    sub.add_parser("balance")
    c = sub.add_parser("community")
    c.add_argument("ref", nargs="?")
    a = ap.parse_args(argv)
    if a.cmd == "text3d":
        return cmd_create("text", a)
    if a.cmd == "image3d":
        return cmd_create("image", a)
    if a.cmd == "estimate":
        is_img = all(re.match(r"^(https?://|data:)", x) or os.path.exists(x) for x in a.source)
        if is_img:
            a.images = a.source
            return cmd_create("image", a)
        a.prompt = " ".join(a.source)
        return cmd_create("text", a)
    return {"status": cmd_status, "download": cmd_download, "balance": cmd_balance,
            "community": cmd_community}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
