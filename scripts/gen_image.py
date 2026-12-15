#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""gen_image: one CLI over every image generator, with provenance on every file.

  uv run scripts/gen_image.py --prompt-file shot.txt --aspect 4:5 -n 4 --out make/          # auto: free route first
  uv run scripts/gen_image.py --provider nvidia --model flux.2-klein-4b --prompt "..." --dry-run
  uv run scripts/gen_image.py --provider gemini --ref refs/03.jpg --ref refs/07.jpg --prompt-file p.txt --yes-spend
  uv run scripts/gen_image.py --provider hf --prompt "..." --synthetic-ref jobs/x/refs           # free keyless Space
  uv run scripts/gen_image.py --provider agy --ref refs/03.jpg --prompt "..." --aspect 4:5        # Gemini subscription CLI
  uv run scripts/gen_image.py --list                                                           # routes + what is usable here

Providers (keys from env only, never printed):
  nvidia   FREE with NVIDIA_API_KEY (build.nvidia.com trial, ~40 req/min). FLUX text-to-image. No reference images.
           flux.2-klein-4b (default, no seed) and flux.3-image-klein. flux.1-dev and flux.1-schnell are dead
           (end of life 2026-12-06, HTTP 410): asking for them exits 2; auto skips them; any 410 skips the route.
  hf       FREE: a public Hugging Face ZeroGPU Space over the Gradio REST API. Keyless works (small anonymous
           quota); HF_TOKEN raises the quota. Default Space black-forest-labs/FLUX.1-schnell. No reference images.
  mflux    FREE local (Apple Silicon, `uv tool install mflux`). First run downloads model weights (GBs).
  gemini   PAID (no free tier for image models). GEMINI_API_KEY or GOOGLE_API_KEY. Nano Banana family. Takes refs.
  agy      SUBSCRIPTION quota (Google Antigravity CLI `agy`, signed in with a Google AI plan): its agent calls the
           built-in Nano Banana `generate_image` tool headless. No API key, not metered per image, but a small
           separate image quota. Takes refs (copied into its scratch workspace). ~1-3 min per call. --model here
           picks the agy DRIVER chat model (`agy models`); omit it to use agy's own default (no name is
           pinned here because display names change between agy releases). The image model id is never reported, so provenance
           says "gemini-image via agy (unverified id)". No seed, no size control beyond the aspect sentence.
  openai   PAID. OPENAI_API_KEY. GPT Image. Refs go through /v1/images/edits.
  fal      PAID. FAL_KEY. Any fal model id (flux, nano-banana, seedream, recraft...). Refs as data URIs on edit models.
  auto     gemini (only with --yes-spend) -> agy -> nvidia -> hf -> openai, fal (only with --yes-spend). Routes
           without a key/CLI are skipped. With --ref, only ref-capable routes (gemini, agy, openai, fal). On a
           quota/availability error it switches to the next route instead of waiting.

Paid providers print the estimated cost and stop unless --yes-spend is given. --dry-run prints the exact request
(keys redacted, base64 truncated) and sends nothing.

Every saved file gets an entry in <out>/provenance.json: file, sha256 of the raw bytes, model, provider, date, prompt,
refs, seed, size. --synthetic-ref REFS_DIR saves into REFS_DIR/synthetic/ and appends a `kind: synthetic` entry to
REFS_DIR/refs.json (group "Synthetic", lesson left empty for you to fill). Synthetic refs never count as real refs.
Exit codes: 0 ok, 1 generation failed, 2 bad usage, 3 spend not approved (plan printed).
"""
import argparse
import base64
import json
import mimetypes
import os
import re
import shlex
import shutil
import signal
import subprocess
import tempfile
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import provenance as prov  # noqa: E402  (same folder; stdlib only)
import safeio  # noqa: E402  (same folder; stdlib only)
import load_brake  # noqa: E402  (same folder; stdlib only)

UA = "no-slop-studio/1.0 gen_image"

# ---------------------------------------------------------------------------------------------- provider table
# cost per image in USD (checked on the providers' pricing pages 2026-12-11); None = see the page.
PROVIDERS = {
    "nvidia": {"env": ["NVIDIA_API_KEY"], "paid": False, "refs": False, "default": "flux.2-klein-4b",
               "models": ["flux.2-klein-4b", "flux.3-image-klein"]},
    "hf": {"env": [], "opt_env": ["HF_TOKEN"], "paid": False, "refs": False,
           "default": "black-forest-labs/FLUX.1-schnell",
           "models": ["black-forest-labs/FLUX.1-schnell", "black-forest-labs/FLUX.1-dev", "Tongyi-MAI/Z-Image-Turbo"]},
    "mflux": {"env": [], "paid": False, "refs": False, "default": "z-image-turbo",
              "models": ["z-image-turbo", "flux2", "flux3"]},
    "gemini": {"env": ["GEMINI_API_KEY", "GOOGLE_API_KEY"], "paid": True, "refs": True, "max_refs": 14,
               "default": "gemini-nano-banana-3",
               "models": ["gemini-nano-banana-3", "gemini-nano-banana-2.1", "gemini-3.1-flash-lite-image",
                          "gemini-3-pro-image", "gemini-3.1-flash-image", "gemini-2.5-flash-image"]},
    "openai": {"env": ["OPENAI_API_KEY"], "paid": True, "refs": True, "max_refs": 16,
               "default": "gpt-image-2.6-flare",
               "models": ["gpt-image-2.6-flare", "gpt-image-2.6-sunburst", "gpt-image-2.5-flare",
                          "gpt-image-2.5-sunburst", "gpt-image-2"]},
    # agy: no pinned default. Without --model, agy uses its own current default driver model; display names
    # change between agy releases and an unknown name exits 0 with no image. List them with `agy models`.
    "agy": {"env": [], "cli": "agy", "paid": False, "refs": True, "max_refs": 10, "default": None,
            "label": "gemini-image via agy (unverified id)", "models": []},
    "fal": {"env": ["FAL_KEY"], "paid": True, "refs": True, "max_refs": 10, "default": "fal-ai/flux/dev",
            "models": ["fal-ai/flux/dev", "fal-ai/flux/schnell", "fal-ai/nano-banana-pro", "fal-ai/nano-banana-pro/edit",
                       "fal-ai/recraft/v4/pro/text-to-image", "fal-ai/bytedance/seedream/v4/edit", "fal-ai/qwen-image"]},
}
# Retired models: never sent. Asking for one explicitly exits 2 with this reason; auto skips the route.
DEAD_MODELS = {
    ("nvidia", "flux.1-dev"): "NVIDIA ended flux.1-dev on 2026-12-06 (end of life, HTTP 410 Gone)",
    ("nvidia", "flux.1-schnell"): "NVIDIA ended flux.1-schnell on 2026-12-06 (end of life, HTTP 410 Gone)",
}
FREE_ORDER = ["agy", "nvidia", "hf"]
PAID_ORDER = ["gemini", "openai", "fal"]
# auto preference: the best image model you can reach first. Gemini API (paid, so only with --yes-spend), then the
# Gemini subscription CLI, then free FLUX routes, then the other paid APIs.
AUTO_ORDER = ["gemini", "agy", "nvidia", "hf", "openai", "fal"]
AGY_QUOTA_RE = re.compile(r"RESOURCE_EXHAUSTED|\b429\b|exhausted your capacity|quota|No capacity available|"
                          r"Too many requests|rate.?limit", re.I)
AGY_IMG_EXT = (".png", ".jpg", ".jpeg", ".webp")

GEMINI_COST = {  # per output image by image_size
    "gemini-nano-banana-3": {"1K": 0.0336, "2K": 0.0504, "4K": 0.113, "8K": 0.3402},
    "gemini-nano-banana-2.1": {"1K": 0.0336, "2K": 0.0504, "4K": 0.113},
    "gemini-3.1-flash-image": {"0.5K": 0.045, "1K": 0.067, "2K": 0.101, "4K": 0.151},  # $60/1M image tokens
    "gemini-3.1-flash-lite-image": {"1K": 0.0336},
    "gemini-3-pro-image": {"1K": 0.134, "2K": 0.134, "4K": 0.24},
    "gemini-2.5-flash-image": {"1K": 0.039},
}
FAL_COST = {"fal-ai/flux/dev": ("per_mp", 0.025), "fal-ai/nano-banana-pro": ("per_image", 0.15),
            "fal-ai/nano-banana-pro/edit": ("per_image", 0.15)}

NVIDIA_DIMS = list(range(768, 1345, 64))      # enum on the NIM reference page
NVIDIA_PIXEL_CAP = {"flux.2-klein-4b": 1062400}  # HTTP 422 above this
NVIDIA_STEPS = {"flux.2-klein-4b": 4, "flux.3-image-klein": 16}
NVIDIA_NO_SEED = {"flux.2-klein-4b"}  # rejects any `seed` field (HTTP 422), even 0


class QuotaError(Exception):
    """429 / exhausted / model-not-enabled: switch route, don't sleep."""


class GenError(Exception):
    pass


class DeadRouteError(GenError):
    """HTTP 410 Gone: the model was retired. Skip the route; retrying never helps."""


# ---------------------------------------------------------------------------------------------- helpers
def env_key(names):
    for n in names:
        v = os.environ.get(n)
        if v:
            return n, v
    return None, None


def agy_bin():
    """Path to the Antigravity CLI: $AGY_BIN, else `agy` on PATH. None if absent."""
    b = os.environ.get("AGY_BIN")
    if b and os.path.isfile(b) and os.access(b, os.X_OK):
        return b
    return shutil.which("agy")


def available(provider):
    spec = PROVIDERS[provider]
    if provider == "mflux":
        return shutil.which("mflux-generate-z-image-turbo") is not None
    if provider == "agy":
        return agy_bin() is not None
    if not spec["env"]:
        return True
    return env_key(spec["env"])[0] is not None


def choose_routes(provider, refs, yes_spend, avail=None):
    """Ordered list of providers to try. Pure function of the inputs (tested offline)."""
    avail = avail or available  # looked up at call time so a patched module-level available() applies
    if provider != "auto":
        return [provider]
    order = [p for p in AUTO_ORDER if yes_spend or not PROVIDERS[p]["paid"]]
    routes = [p for p in order if avail(p) and (not refs or PROVIDERS[p]["refs"])]
    return routes


def parse_size(size, aspect):
    """-> (w, h) or None, aspect string like '4:5' or None."""
    wh = None
    if size:
        m = re.fullmatch(r"(\d+)[xX](\d+)", size.strip())
        if not m:
            raise SystemExit("--size must look like 1024x1280")
        wh = (int(m.group(1)), int(m.group(2)))
        if not aspect:
            from math import gcd
            g = gcd(*wh)
            aspect = "%d:%d" % (wh[0] // g, wh[1] // g)
    if aspect and not re.fullmatch(r"\d+:\d+", aspect):
        raise SystemExit("--aspect must look like 4:5")
    return wh, aspect


def ratio(aspect):
    a, b = aspect.split(":")
    return int(a) / int(b)


def nvidia_dims(model, wh, aspect):
    """Pick the allowed (w, h) closest to the requested ratio, largest area under the model's pixel cap."""
    target = wh[0] / wh[1] if wh else (ratio(aspect) if aspect else 1.0)
    cap = NVIDIA_PIXEL_CAP.get(model, 1344 * 1344)
    best = None
    for w in NVIDIA_DIMS:
        for h in NVIDIA_DIMS:
            if w * h > cap:
                continue
            err = abs((w / h) - target) / target
            key = (round(err, 3), -(w * h))
            if best is None or key < best[0]:
                best = (key, (w, h))
    return best[1]


def gemini_aspect(aspect, wh):
    allowed = ["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9", "1:4", "4:1", "1:8", "8:1"]
    if not aspect and not wh:
        return None
    t = ratio(aspect) if aspect else wh[0] / wh[1]
    return min(allowed, key=lambda a: abs(ratio(a) - t))


def openai_size(wh, aspect):
    if wh:
        w, h = (max(16, round(v / 16) * 16) for v in wh)
        return "%dx%d" % (w, h)
    if not aspect:
        return "1024x1024"
    r = ratio(aspect)
    if abs(r - 1) < 0.05:
        return "1024x1024"
    return "1536x1024" if r > 1 else "1024x1536"


def img_mime(path):
    return mimetypes.guess_type(path)[0] or "image/png"


def b64file(path):
    with open(path, "rb") as fh:
        return base64.b64encode(fh.read()).decode()


def sniff_ext(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.lstrip()[:5] in (b"<?xml", b"<svg ") or b"<svg" in data[:200]:
        return ".svg"
    return ".bin"


def slug(text, n=32):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:n].rstrip("-") or "image")


def redact(obj):
    """Deep copy with long base64 strings shortened (keys never enter request bodies here)."""
    if isinstance(obj, dict):
        return {k: redact(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(v) for v in obj]
    if isinstance(obj, str) and len(obj) > 200 and re.fullmatch(r"[A-Za-z0-9+/=:;,._-]+", obj[:200]):
        return obj[:40] + "...<%d chars>" % len(obj)
    return obj


def http(url, body=None, headers=None, timeout=300, method=None, raw=False):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    h = {"User-Agent": UA}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method or ("POST" if data else "GET"))
    try:
        with safeio.urlopen(req, timeout=timeout) as r:
            payload = safeio.read_capped(r, safeio.MAX_IMAGE_BYTES * 2)
            return payload if raw else json.loads(payload.decode() or "{}")
    except urllib.error.HTTPError as e:
        msg = safeio.redact(e.read(400).decode("utf-8", "ignore"))
        if e.code == 410:
            raise DeadRouteError("HTTP 410 Gone (model retired): %s" % msg)
        if e.code == 429 or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower() or (
                e.code == 404 and "Function" in msg):
            raise QuotaError("HTTP %s %s" % (e.code, msg))
        raise GenError("HTTP %s %s" % (e.code, msg))
    except urllib.error.URLError as e:
        raise GenError("network: %s" % e.reason)


# ---------------------------------------------------------------------------------------------- request builders
def build_request(provider, model, prompt, refs, wh, aspect, n, seed, image_size, quality, key="<KEY>"):
    """Return a dict describing the HTTP call(s). Pure: no network (tested offline)."""
    if provider == "nvidia":
        w, h = nvidia_dims(model, wh, aspect)
        body = {"prompt": prompt, "width": w, "height": h, "steps": NVIDIA_STEPS.get(model, 20)}
        if model not in NVIDIA_NO_SEED:
            body["seed"] = seed or 0
        return {"url": "https://ai.api.nvidia.com/v1/genai/black-forest-labs/" + model, "method": "POST",
                "headers": {"Authorization": "Bearer " + key, "Accept": "application/json",
                            "Content-Type": "application/json"},
                "json": body, "calls": n, "size": "%dx%d" % (w, h)}
    if provider == "gemini":
        parts = [{"text": prompt}]
        for r in refs:
            parts.append({"inlineData": {"mimeType": img_mime(r), "data": b64file(r) if os.path.exists(r) else r}})
        gen = {"responseModalities": ["TEXT", "IMAGE"]}
        ic = {}
        ga = gemini_aspect(aspect, wh)
        if ga:
            ic["aspectRatio"] = ga
        if image_size:
            ic["imageSize"] = image_size
        if ic:
            gen["imageConfig"] = ic
        if seed:
            gen["seed"] = seed
        return {"url": "https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model,
                "method": "POST", "headers": {"x-goog-api-key": key, "Content-Type": "application/json"},
                "json": {"contents": [{"role": "user", "parts": parts}], "generationConfig": gen},
                "calls": n, "size": "%s %s" % (ga or "model default", image_size or "1K")}
    if provider == "openai":
        size = openai_size(wh, aspect)
        if refs:
            fields = {"model": model, "prompt": prompt, "n": str(n), "size": size}
            if quality:
                fields["quality"] = quality
            return {"url": "https://api.openai.com/v1/images/edits", "method": "POST",
                    "headers": {"Authorization": "Bearer " + key}, "multipart": fields,
                    "files": [("image[]", r) for r in refs], "calls": 1, "size": size}
        body = {"model": model, "prompt": prompt, "n": n, "size": size}
        if quality:
            body["quality"] = quality
        return {"url": "https://api.openai.com/v1/images/generations", "method": "POST",
                "headers": {"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                "json": body, "calls": 1, "size": size}
    if provider == "fal":
        body = {"prompt": prompt, "num_images": n}
        if refs:
            body["image_urls"] = ["data:%s;base64,%s" % (img_mime(r), b64file(r) if os.path.exists(r) else r)
                                  for r in refs]
        if "flux" in model or "qwen" in model or "recraft" in model:
            if wh:
                body["image_size"] = {"width": wh[0], "height": wh[1]}
            elif aspect:
                r = ratio(aspect)
                w = 1024 if r >= 1 else int(round(1024 * r / 16) * 16)
                h = 1024 if r <= 1 else int(round(1024 / r / 16) * 16)
                body["image_size"] = {"width": w, "height": h}
        elif aspect:
            body["aspect_ratio"] = aspect
        if seed:
            body["seed"] = seed
        return {"url": "https://fal.run/" + model, "method": "POST",
                "headers": {"Authorization": "Key " + key, "Content-Type": "application/json"},
                "json": body, "calls": 1, "size": str(body.get("image_size") or body.get("aspect_ratio") or "default")}
    if provider == "hf":
        host = re.sub(r"[^a-z0-9-]", "-", model.lower().replace("/", "-"))
        base = "https://%s.hf.space" % host
        w, h = wh or nvidia_dims("flux.2-klein-4b", None, aspect)
        if model.lower().startswith("black-forest-labs/flux.1-schnell"):
            data, api = [prompt, seed or 0, not bool(seed), w, h, 4], "infer"
        elif model.lower().startswith("black-forest-labs/flux.1-dev"):
            data, api = [prompt, seed or 0, not bool(seed), w, h, 3.5, 28], "infer"
        else:
            data, api = None, None  # filled from /gradio_api/info at run time
        hdr = {"Content-Type": "application/json"}
        if key and key != "<none>":
            hdr["Authorization"] = "Bearer " + key
        return {"url": "%s/gradio_api/call/%s" % (base, api or "<from /gradio_api/info>"), "base": base,
                "api": api, "method": "POST", "headers": hdr, "json": {"data": data}, "calls": n,
                "size": "%dx%d" % (w, h), "wh": (w, h)}
    if provider == "agy":
        return agy_request(model, prompt, refs, wh, aspect, n)
    if provider == "mflux":
        w, h = wh or nvidia_dims("mflux", None, aspect)
        cmd = ["mflux-generate-" + model, "--prompt", prompt, "--width", str(w), "--height", str(h),
               "--seed", str(seed or int(time.time()) % 100000), "-q", "8"]
        if model == "z-image-turbo":
            cmd += ["--steps", "9"]
        return {"cmd": cmd, "calls": n, "size": "%dx%d" % (w, h)}
    raise SystemExit("unknown provider %s" % provider)


def agy_ref_names(refs):
    return ["ref_%02d%s" % (i, os.path.splitext(r)[1].lower() or ".png") for i, r in enumerate(refs, 1)]


def agy_instruction(prompt, ref_names, aspect, n, stem="image"):
    """The message the agy agent gets. Pure (tested offline)."""
    lines = ["Use your image generation tool with the highest-quality image model you have.",
             "Generate exactly %d image%s%s." % (n, "s" if n > 1 else "", (", aspect ratio %s" % aspect) if aspect
                                               else "")]
    if ref_names:
        lines.append("Reference images are in the current directory: %s. Pass them to the image tool as input "
                     "images, in that order (image 1 = %s)." % (", ".join(ref_names), ref_names[0]))
    lines.append("Image brief:\n<<<\n%s\n>>>" % prompt.strip())
    names = ", ".join("%s_%02d.<ext>" % (stem, i) for i in range(1, n + 1))
    lines.append("Copy each file the tool produced into the current directory as %s, keeping the tool's own file "
                 "format and extension (do not convert or re-encode). Touch nothing outside this directory. Do not "
                 "inspect any other file, run Python imports, open URLs, or launch a browser. If the tool refuses or "
                 "hits a quota, reply with its exact error text. Otherwise reply with the file names only." % names)
    return "\n".join(lines)


# agy's generate_image tool args seen in its transcript (agy 1.5.28): Prompt, ImageName, ImagePaths (refs),
# AspectRatio with only these values. 4:5 came back as 3:4 (864x1152), 1:1 as 1024x1024.
AGY_ASPECTS = ["1:1", "2:3", "3:2", "3:4", "4:3", "9:16", "16:9"]


def agy_aspect(aspect, wh):
    if not aspect and not wh:
        return None
    t = ratio(aspect) if aspect else wh[0] / wh[1]
    return min(AGY_ASPECTS, key=lambda a: abs(ratio(a) - t))


def agy_request(model, prompt, refs, wh, aspect, n):
    ga = agy_aspect(aspect, wh)
    names = agy_ref_names(refs)
    text = agy_instruction(prompt, names, ga, n)
    cmd = [agy_bin() or "agy", "-p", text] + (["--model", model] if model else []) + [
        "--sandbox", "--dangerously-skip-permissions", "--output-format", "json", "--print-timeout", "<timeout>s"]
    return {"cmd": cmd, "calls": 1, "n": n, "refs": list(zip(refs, names)), "size": ga or "model default",
            "stem": "image"}


def estimate_cost(provider, model, req, n, image_size):
    """-> (usd or None, text)."""
    if provider == "agy":
        return 0.0, "subscription quota (Google AI plan via agy; not billed per image, small image pool)"
    if not PROVIDERS[provider]["paid"]:
        return 0.0, "free route (rate-limited, not metered)"
    if provider == "gemini":
        table = GEMINI_COST.get(model)
        if table:
            per = table.get(image_size or "1K") or max(table.values())
            usd = per * n
            return usd, "~$%.4f/image x %d = ~$%.2f plus input tokens (ai.google.dev pricing)" % (per, n, usd)
        return None, "unknown model price: check ai.google.dev/gemini-api/docs/pricing"
    if provider == "openai":
        return None, ("$30 per 1M image output tokens on gpt-image-2.6 (the guide's calculator example: 824 tokens = "
                      "$0.025); higher quality/size costs more. x %d images. Check the calculator first." % n)
    if provider == "fal":
        rule = FAL_COST.get(model)
        if rule and rule[0] == "per_image":
            return rule[1] * n, "$%.3f/image x %d = $%.2f (fal model page)" % (rule[1], n, rule[1] * n)
        if rule and rule[0] == "per_mp":
            sz = req["json"].get("image_size") or {"width": 1024, "height": 1024}
            mp = -(-sz["width"] * sz["height"] // 1000000)
            usd = rule[1] * mp * n
            return usd, "$%.3f/MP x %d MP x %d = $%.3f (fal model page)" % (rule[1], mp, n, usd)
        return None, "see https://fal.ai/models/%s for the price" % model
    return None, "unknown"


# ---------------------------------------------------------------------------------------------- runners
def multipart(fields, files):
    boundary = "----nss" + uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, k, v)).encode())
    for name, path in files:
        with open(path, "rb") as fh:
            data = fh.read()
        out.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n"
                    % (boundary, name, os.path.basename(path), img_mime(path))).encode() + data + b"\r\n")
    out.append(("--%s--\r\n" % boundary).encode())
    return b"".join(out), "multipart/form-data; boundary=" + boundary


def fetch_url(url, headers=None, auth_host=None):
    """GET result bytes. Credentials ride along only to auth_host: a Space (third-party code) chooses the result
    URL, and must not be able to point it at another host and collect the HF token."""
    if headers and auth_host and urllib.parse.urlsplit(url).netloc.lower() != auth_host.lower():
        headers = None
    return http(url, headers=headers, raw=True, timeout=120)


def run_provider(provider, model, req, timeout):
    """Send the request(s). Returns a list of (bytes, meta) per image."""
    images = []
    if provider == "nvidia":
        for _ in range(req["calls"]):
            d = http(req["url"], req["json"], req["headers"], timeout)
            art = (d.get("artifacts") or [{}])[0]
            if not art.get("base64"):
                raise GenError("no image: finishReason=%s (CONTENT_FILTERED: shorten the prompt, drop brand words)"
                               % art.get("finishReason"))
            images.append((base64.b64decode(art["base64"]), {"seed": art.get("seed")}))
    elif provider == "gemini":
        for _ in range(req["calls"]):
            d = http(req["url"], req["json"], req["headers"], timeout)
            got = False
            for cand in d.get("candidates", []):
                for part in (cand.get("content") or {}).get("parts", []):
                    blob = part.get("inlineData") or part.get("inline_data")
                    if blob and blob.get("data"):
                        images.append((base64.b64decode(blob["data"]), {"mime": blob.get("mimeType")}))
                        got = True
            if not got:
                fb = d.get("promptFeedback") or (d.get("candidates") or [{}])[0].get("finishReason")
                raise GenError("no image in response (%s)" % fb)
    elif provider == "openai":
        if "multipart" in req:
            body, ctype = multipart(req["multipart"], req["files"])
            hdr = dict(req["headers"], **{"Content-Type": ctype})
            d = http(req["url"], body, hdr, timeout)
        else:
            d = http(req["url"], req["json"], req["headers"], timeout)
        for it in d.get("data", []):
            if it.get("b64_json"):
                images.append((base64.b64decode(it["b64_json"]), {}))
            elif it.get("url"):
                images.append((fetch_url(it["url"]), {}))
    elif provider == "fal":
        d = http(req["url"], req["json"], req["headers"], timeout)
        for it in d.get("images", []):
            images.append((fetch_url(it["url"]), {"seed": d.get("seed")}))
    elif provider == "hf":
        base, api, data = req["base"], req["api"], req["json"]["data"]
        if api is None:
            api, data = hf_args_from_info(base, req)
        for i in range(req["calls"]):
            d = http("%s/gradio_api/call/%s" % (base, api), {"data": data}, req["headers"], 60)
            ev = d.get("event_id")
            raw = http("%s/gradio_api/call/%s/%s" % (base, api, ev), headers=req["headers"], timeout=timeout,
                       raw=True).decode("utf-8", "ignore")
            if "event: error" in raw:
                tail = raw.split("event: error", 1)[1][:300]
                if "quota" in tail.lower() or "GPU" in tail:
                    raise QuotaError("Space error: %s" % tail.strip())
                raise GenError("Space error: %s" % tail.strip())
            m = re.search(r"event: complete\s*\ndata: (.*)", raw)
            if not m:
                raise GenError("Space returned no result: %s" % raw[:200])
            out = json.loads(m.group(1))
            fileobj = next((o for o in out if isinstance(o, dict) and o.get("url")), None)
            if not fileobj:
                raise GenError("Space result had no file: %s" % str(out)[:200])
            images.append((fetch_url(fileobj["url"], req["headers"],
                                    auth_host=urllib.parse.urlsplit(base).netloc), {"seed": out[-1] if out else None}))
            if isinstance(data, list) and len(data) > 2 and isinstance(data[2], bool) and not data[2]:
                data = list(data)
                data[1] = int(data[1]) + 1  # deliberate next seed for the next variant
    elif provider == "agy":
        images = run_agy(req, timeout)
    elif provider == "mflux":
        for i in range(req["calls"]):
            load_brake.wait_for_load(label="mflux (local model)")  # a busy machine + local GPU job can freeze it
            tmp = os.path.join(tempfile.mkdtemp(), "out.png")
            cmd = list(req["cmd"])
            si = cmd.index("--seed") + 1
            cmd[si] = str(int(cmd[si]) + i)
            r = subprocess.run(cmd + ["--output", tmp], capture_output=True, text=True)
            if r.returncode != 0 or not os.path.exists(tmp):
                raise GenError("mflux failed: %s" % (r.stderr or r.stdout)[-300:])
            with open(tmp, "rb") as fh:
                images.append((fh.read(), {"seed": int(cmd[si])}))
    return images


def agy_parse(stdout):
    """Last JSON object line of `agy --output-format json` -> dict ({} if none)."""
    for line in reversed((stdout or "").strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return {}


def agy_brain_dir(conversation_id):
    root = os.environ.get("AGY_BRAIN_DIR") or os.path.join(os.path.expanduser("~"), ".gemini", "antigravity-cli",
                                                           "brain")
    return os.path.join(root, safeio.safe_name(conversation_id)) if conversation_id else None


def agy_collect(workdir, ref_names, brain, since, n):
    """Images the run produced: the copies in the workdir first (portable), else the tool's raw files in agy's
    per-conversation folder. Newest n, oldest first."""
    def imgs(d, skip=()):
        if not d or not os.path.isdir(d):
            return []
        out = []
        for f in os.listdir(d):
            fp = os.path.join(d, f)
            if os.path.islink(fp):  # a link the agent made could point at any file on disk: never follow it
                continue
            if f.lower().endswith(AGY_IMG_EXT) and f not in skip and os.path.isfile(fp) and \
                    os.path.getmtime(fp) >= since - 1:
                out.append(fp)
        return sorted(out, key=os.path.getmtime)
    found = imgs(workdir, set(ref_names)) or imgs(brain)
    return found[-n:]


def agy_driver(cmd):
    """The --model passed to agy, or a note that agy picked its own default."""
    return cmd[cmd.index("--model") + 1] if "--model" in cmd else "agy default"


def run_agy(req, timeout):
    exe = agy_bin()
    if not exe:
        raise GenError("agy not found: install Google Antigravity CLI or set AGY_BIN")
    n = req.get("n", 1)
    budget = max(timeout, 200 + 150 * n)  # one image took 80 s; batches retry frames themselves
    workdir = tempfile.mkdtemp(prefix="nss-agy-")
    try:
        for src, name in req["refs"]:
            shutil.copyfile(src, os.path.join(workdir, name))
        cmd = [exe] + req["cmd"][1:]
        cmd[cmd.index("--print-timeout") + 1] = "%ds" % budget
        since = time.time()
        proc = subprocess.Popen(cmd, cwd=workdir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, start_new_session=True)
        try:
            out, err = proc.communicate(timeout=budget + 60)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)  # orphaned agy runs block later calls
            proc.communicate()
            raise GenError("agy timed out after %ds (unproven, not unavailable: retry once, then switch)"
                           % (budget + 60))
        d = agy_parse(out)
        cid = d.get("conversation_id")
        brain = agy_brain_dir(cid)
        files = agy_collect(workdir, [nm for _, nm in req["refs"]], brain, since, n)
        if not files:
            said = (d.get("response") or out or "")[-600:] + " " + (err or "")[-600:]
            trail = ""
            tpath = os.path.join(brain, ".system_generated", "logs", "transcript.jsonl") if brain else ""
            if tpath and os.path.exists(tpath):
                with open(tpath, encoding="utf-8", errors="ignore") as fh:
                    trail = fh.read()[-20000:]
            m = AGY_QUOTA_RE.search(said) or AGY_QUOTA_RE.search(trail)
            if m:
                ctx = (said if AGY_QUOTA_RE.search(said) else trail)
                i = ctx.find(m.group(0))
                raise QuotaError("agy image quota/capacity: %s" % ctx[max(0, i - 120):i + 200].strip())
            if "Available models" in said or "not recognized" in said:
                raise GenError("agy rejected --model %r: pick one from `agy models`, or omit --model"
                               % agy_driver(cmd))
            raise GenError("agy exit %s status %s, no image saved: %s" % (proc.returncode, d.get("status"),
                                                                           said.strip()[:300]))
        images = []
        for fp in files:
            with open(fp, "rb") as fh:
                data = fh.read(safeio.MAX_IMAGE_BYTES + 1)
            if len(data) > safeio.MAX_IMAGE_BYTES or safeio.image_kind(data) in (None, "svg"):
                continue  # only raster images leave the agy workspace
            images.append((data, {"prov": {"agy_driver": agy_driver(cmd), "agy_conversation": cid}}))
        if not images:
            raise GenError("agy left files, but none is a raster image under the size cap")
        return images
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def hf_args_from_info(base, req):
    """Fill a Space's first named endpoint from /gradio_api/info by parameter name."""
    info = http(base + "/gradio_api/info", timeout=30)
    api, spec = next(iter(info["named_endpoints"].items()))
    prompt = req.get("prompt", "")
    w, h = req["wh"]
    vals = []
    for p in spec["parameters"]:
        name = (p.get("parameter_name") or "").lower()
        enum = (p.get("type") or {}).get("enum")
        if name in ("prompt", "text", "positive_prompt"):
            vals.append(prompt)
        elif name == "width":
            vals.append(w)
        elif name == "height":
            vals.append(h)
        elif name in ("resolution", "size") and enum:
            vals.append(min(enum, key=lambda e: _enum_ratio_err(e, w / h)))
        else:
            vals.append(p.get("parameter_default"))
    return api.lstrip("/"), vals


def _enum_ratio_err(e, target):
    m = re.match(r"(\d+)\s*[xX*]\s*(\d+)", str(e))
    return abs(int(m.group(1)) / int(m.group(2)) - target) if m else 9


# ---------------------------------------------------------------------------------------------- outputs
def append_synthetic_ref(refs_dir, rel_file, provider, model, prompt, refs, sha, date):
    path = os.path.join(refs_dir, "refs.json")
    items = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            txt = fh.read().strip()
            items = json.loads(txt) if txt else []
    items.append({
        "file": rel_file, "url": "", "creator": "%s/%s" % (provider, model), "source": "synthetic:%s" % provider,
        "group": "Synthetic", "score": None, "lesson": "", "licence": "generated: see synthetic/provenance.json",
        "kind": "synthetic", "model": model, "prompt": prompt, "refs": refs, "sha256": sha, "date": date,
    })
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(items, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)
    return path


def save_images(images, out_dir, provider, model, prompt, refs, req, args, synthetic_refs_dir=None):
    os.makedirs(out_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = safeio.safe_name(args.name, maxlen=60) if args.name else slug(prompt)
    saved = []
    for i, (data, meta) in enumerate(images, 1):
        fname = "%s_%s_%s_%02d%s" % (base, provider, stamp, i, sniff_ext(data))
        path = os.path.join(out_dir, fname)
        with open(path, "wb") as fh:
            fh.write(data)
        sha = prov.sha256_bytes(data)
        date = prov.now_iso()
        entry = prov.make_entry(path, model, provider, prompt, refs=refs, date=date, sha=sha,
                                kind="synthetic-ref" if synthetic_refs_dir else "generated",
                                seed=meta.get("seed"), size=req.get("size"), variant=i, **meta.get("prov", {}))
        prov.append(path, entry)
        if synthetic_refs_dir:
            rel = os.path.relpath(path, synthetic_refs_dir)
            append_synthetic_ref(synthetic_refs_dir, rel, provider, model, prompt, refs, sha, date)
        saved.append(path)
    return saved


def print_request(provider, model, req, cost_txt):
    shown = {k: v for k, v in req.items() if k not in ("headers", "json", "multipart", "files", "cmd", "wh",
                                                      "refs", "prompt")}
    print("provider: %s   model: %s" % (provider, model))
    if "cmd" in req:
        print("command:", shlex.join(req["cmd"]) if hasattr(shlex, "join") else " ".join(req["cmd"]))
        if req.get("refs"):
            print("refs copied into the agy workspace as:", ", ".join("%s <- %s" % (nm, s) for s, nm in req["refs"]))
    else:
        hdr = {k: ("<redacted>" if k.lower() in ("authorization", "x-goog-api-key") else v)
               for k, v in req["headers"].items()}
        print("request:", json.dumps({"url": req["url"], "headers": hdr}, indent=None))
        if "json" in req:
            print("body:", json.dumps(redact(req["json"]), ensure_ascii=False)[:2000])
        if "multipart" in req:
            print("multipart fields:", json.dumps(req["multipart"]), "files:", [f for _, f in req["files"]])
    print("plan:", json.dumps(shown))
    print("cost:", cost_txt)


def list_routes():
    print("%-7s %-5s %-5s %-10s %s" % ("route", "paid", "refs", "usable", "default model / models"))
    for p, s in PROVIDERS.items():
        usable = "yes" if available(p) else "no"
        if p == "hf" and not env_key(["HF_TOKEN"])[0]:
            usable = "yes(anon)"
        if p == "agy" and usable == "yes":
            usable = "yes(cli)"
        print("%-7s %-5s %-5s %-10s %s | %s" % (p, "yes" if s["paid"] else "free", "yes" if s["refs"] else "no",
                                                usable, s["default"] or "(CLI's own default; `agy models` lists names)",
                                                ", ".join(s["models"])))
    print("auto order: %s (paid ones only with --yes-spend)" % " -> ".join(AUTO_ORDER))
    for (p, m), why in DEAD_MODELS.items():
        print("dead:   %s/%s: %s" % (p, m, why))


# ---------------------------------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--provider", default="auto", choices=["auto"] + list(PROVIDERS))
    ap.add_argument("--model", help="model id (defaults per provider; see --list)")
    ap.add_argument("--prompt")
    ap.add_argument("--prompt-file")
    ap.add_argument("--ref", nargs="+", action="extend", default=[], help="reference image(s); style ref first")
    ap.add_argument("--size", help="WxH, e.g. 1024x1280")
    ap.add_argument("--aspect", help="W:H, e.g. 4:5")
    ap.add_argument("--image-size", choices=["1K", "2K", "4K", "8K"], help="Gemini output tier")
    ap.add_argument("--quality", help="OpenAI quality: low|medium|high|xhigh|max")
    ap.add_argument("--seed", type=int)
    ap.add_argument("-n", type=int, default=1, help="variants (make them differ on purpose in the prompt)")
    ap.add_argument("--out", default="make", help="output folder (provenance.json is written here)")
    ap.add_argument("--name", help="file name stem")
    ap.add_argument("--synthetic-ref", nargs="?", const="refs", metavar="REFS_DIR",
                    help="save into REFS_DIR/synthetic/ and append kind=synthetic to REFS_DIR/refs.json")
    ap.add_argument("--yes-spend", action="store_true", help="allow paid providers")
    ap.add_argument("--dry-run", action="store_true", help="print the request, send nothing")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--list", action="store_true", help="show routes and what is usable here")
    a = ap.parse_args(argv)

    if a.list:
        list_routes()
        return 0
    prompt = a.prompt
    if a.prompt_file:
        with open(a.prompt_file, encoding="utf-8") as fh:
            prompt = fh.read().strip()
    if not prompt:
        ap.error("give --prompt or --prompt-file")
    for r in a.ref:
        if not os.path.exists(r):
            ap.error("reference not found: %s" % r)
    if a.n < 1 or a.n > 8:
        ap.error("-n must be 1-8")
    wh, aspect = parse_size(a.size, a.aspect)

    if a.provider != "auto" and a.model and (a.provider, a.model) in DEAD_MODELS:
        print("%s/%s is dead: %s. Use --model %s (or --provider auto)." % (
            a.provider, a.model, DEAD_MODELS[(a.provider, a.model)], PROVIDERS[a.provider]["default"]),
            file=sys.stderr)
        return 2
    routes = choose_routes(a.provider, a.ref, a.yes_spend)
    if a.provider == "auto" and a.model:
        for p in list(routes):
            if (p, a.model) in DEAD_MODELS:
                print("skipping %s/%s: dead (%s)" % (p, a.model, DEAD_MODELS[(p, a.model)]), file=sys.stderr)
                routes.remove(p)
    if not routes:
        if a.ref:
            print("no route that takes reference images is usable. Free routes (nvidia, hf) are text-only. "
                  "Sign in to the Antigravity CLI (`agy`, Google AI plan quota), or set GEMINI_API_KEY/"
                  "OPENAI_API_KEY/FAL_KEY and pass --yes-spend, or drop --ref and describe the ref's lesson in "
                  "words.", file=sys.stderr)
        else:
            print("no usable route. Free: export NVIDIA_API_KEY (build.nvidia.com) or let hf run keyless. "
                  "Paid: add --yes-spend with a key set.", file=sys.stderr)
        return 2

    out_dir = a.out
    synth_dir = None
    if a.synthetic_ref:
        synth_dir = a.synthetic_ref
        out_dir = os.path.join(synth_dir, "synthetic")

    last_err = None
    for i, provider in enumerate(routes):
        spec = PROVIDERS[provider]
        model = a.model if (a.model and (a.provider != "auto" or a.model in spec["models"])) else spec["default"]
        if a.ref and not spec["refs"]:
            print("note: %s cannot take reference images; they will be ignored." % provider, file=sys.stderr)
        env_names = spec["env"] or spec.get("opt_env", [])
        key_name, key = env_key(env_names)
        if spec["env"] and not key and not a.dry_run:
            print("%s: %s not set" % (provider, " or ".join(spec["env"])), file=sys.stderr)
            last_err = "missing key"
            continue
        req = build_request(provider, model, prompt, a.ref if spec["refs"] else [], wh, aspect, a.n, a.seed,
                            a.image_size, a.quality, key=key or "<none>")
        req["prompt"] = prompt
        usd, cost_txt = estimate_cost(provider, model, req, a.n, a.image_size)
        if a.dry_run:
            print_request(provider, model, req, cost_txt)
            if spec["env"] and not key:
                print("key: %s absent in this shell (dry-run only)" % " or ".join(spec["env"]))
            if spec["paid"] and not a.yes_spend:
                print("spend: NOT approved (needs --yes-spend)")
            print("routes: %s" % " -> ".join(routes))
            return 0
        if spec["paid"] and not a.yes_spend:
            print_request(provider, model, req, cost_txt)
            print("spend not approved: rerun with --yes-spend after the owner says yes.", file=sys.stderr)
            return 3
        print("generating: %s/%s x%d (%s) cost: %s" % (provider, model, a.n, req.get("size"), cost_txt))
        try:
            imgs = run_provider(provider, model, req, a.timeout)
        except QuotaError as e:
            last_err = str(e)
            print("quota/availability on %s/%s: %s -> switching route" % (provider, model, e), file=sys.stderr)
            continue
        except DeadRouteError as e:
            last_err = str(e)
            print("%s/%s is retired (%s): skipping this route; add it to DEAD_MODELS in gen_image.py"
                  % (provider, model, e), file=sys.stderr)
            if a.provider == "auto":
                continue
            return 1
        except GenError as e:
            last_err = str(e)
            print("failed on %s/%s: %s" % (provider, model, e), file=sys.stderr)
            if a.provider == "auto":
                continue
            return 1
        if not imgs:
            last_err = "no images returned"
            continue
        label = spec.get("label", model)  # agy: --model is the driver; the image model id is unreported
        saved = save_images(imgs, out_dir, provider, label, prompt, a.ref, req, a, synth_dir)
        for p in saved:
            print(p)
        print("provenance: %s" % os.path.join(out_dir, prov.LEDGER))
        if synth_dir:
            print("refs.json: %s (kind=synthetic; fill in 'lesson'; never counts toward the real-ref minimum)"
                  % os.path.join(synth_dir, "refs.json"))
        print("next: view every variant at 100% crop; run qa_gate.py before showing anyone.")
        return 0
    print("all routes failed; last error: %s" % last_err, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
