#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""doctor: what can this machine actually do? Prints keys (PRESENT/absent, never values), CLIs, Python modules,
companion skills, MCP servers, and the resulting routes for image / edit / video / 3D / audio / QA.

  uv run scripts/doctor.py            table + routes
  uv run scripts/doctor.py --json     same data as JSON (for agents)

Run it once per session before planning generation, so you don't plan around a tool that isn't there.
It reads env var NAMES and checks whether files exist. It never reads .env files or prints a secret.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HOME = os.path.expanduser("~")

KEYS = [  # (env names, provider, what it unlocks, paid?)
    (["NVIDIA_API_KEY"], "nvidia", "FLUX text-to-image (free trial key, ~40 req/min)", False),
    (["GEMINI_API_KEY", "GOOGLE_API_KEY"], "gemini", "Nano Banana image/edit, Omni video, Lyria music", True),
    (["OPENAI_API_KEY"], "openai", "GPT Image generate/edit", True),
    (["FAL_KEY"], "fal", "FLUX, Seedream/Seedance, Kling, Recraft, Hunyuan3D, ElevenLabs...", True),
    (["HF_TOKEN", "HUGGING_FACE_HUB_TOKEN"], "hf", "bigger ZeroGPU Space quota; Inference Providers (credits)", False),
    (["REPLICATE_API_TOKEN"], "replicate", "Replicate model zoo", True),
    (["IDEOGRAM_API_KEY"], "ideogram", "type-heavy images, SVG", True),
    (["RECRAFT_API_TOKEN", "RECRAFT_API_KEY"], "recraft", "vector / brand-style images", True),
    (["MESHY_API_KEY"], "meshy", "text/image-to-3D, rigging (Pro plan)", True),
    (["ELEVENLABS_API_KEY"], "elevenlabs", "voice, SFX, music", True),
    (["SI_API_KEY", "DATA_GOV_API_KEY"], "smithsonian", "higher Smithsonian rate limit (DEMO_KEY works without)", False),
]
CLIS = ["blender", "ffmpeg", "ffprobe", "tesseract", "node", "npx", "uv", "magick", "convert", "exiftool",
        "mflux-generate-z-image-turbo", "comfy", "ollama", "realesrgan-ncnn-vulkan", "gh", "agy", "gemini"]
MODULES = ["PIL", "numpy", "playwright", "cv2", "fontTools", "gradio_client", "huggingface_hub"]
COMPANIONS = {  # name -> what it adds (all optional)
    "impeccable": "UI design craft + critique", "hallmark": "website/page design system",
    "interface-design": "dashboards and app UI", "design-taste-frontend": "frontend taste rules",
    "better-typography": "type scale, wrapping, rendering", "frontend-design": "distinctive frontend",
    "social-reel-production": "reels, captions, video assembly", "huashu-motion": "motion graphics in code",
    "rossark-motion-skill": "believable animation", "game-asset-sourcing": "licence-clean 3D/game assets",
    "blender-core": "Blender 5 scripting", "blender-asset-qa": "mesh QA gate",
    "blender-workflow-recipes": "Blender playbooks", "real-sound": "realistic soundtracks",
    "earshot": "listening judge for audio", "nvidia-image-gen": "FLUX on the NVIDIA key",
    "colab-video-factory": "AI video via ZeroGPU / Gemini / Colab", "photo-edit-renders": "edit real photos",
    "fma-music-sourcing": "free music sourcing", "songwriting-and-ai-music": "Suno prompts",
    "shadcn": "component library", "popular-web-designs": "real design systems",
}
SKILL_ROOTS = [os.path.join(HOME, ".claude", "skills"), os.path.join(HOME, ".hermes", "skills"),
               os.path.join(HOME, ".agents", "skills"), os.path.join(HOME, ".codex", "skills")]


def key_status():
    rows = []
    for names, prov, what, paid in KEYS:
        found = next((n for n in names if os.environ.get(n)), None)
        rows.append({"provider": prov, "env": "/".join(names), "status": "PRESENT" if found else "absent",
                     "via": found, "unlocks": what, "paid": paid})
    hf_file = os.path.exists(os.path.join(HOME, ".cache", "huggingface", "token"))
    return rows, hf_file


def cli_status():
    out = {}
    for c in CLIS:
        p = shutil.which(c)
        ver = ""
        if p and c in ("blender", "ffmpeg", "tesseract", "node", "uv", "magick"):
            flag = "-v" if c == "node" else "--version"
            try:
                r = subprocess.run([p, flag], capture_output=True, text=True, timeout=20)
                ver = ((r.stdout or r.stderr).strip().splitlines() or [""])[0][:60]
            except Exception:
                ver = "?"
        out[c] = {"path": p, "version": ver}
    return out


def agy_status(clis):
    """Google Antigravity CLI (`agy`): a Google AI plan subscription route to Nano Banana, no API key.
    Runs `agy usage` (reads quota percentages, spends nothing) with a short timeout. Never runs a prompt."""
    path = os.environ.get("AGY_BIN") or clis.get("agy", {}).get("path")
    if not path:
        return {"path": None, "signed_in": None, "gemini_quota": []}
    info = {"path": path, "signed_in": None, "gemini_quota": []}
    try:
        r = subprocess.run([path, "usage"], capture_output=True, text=True, timeout=25, stdin=subprocess.DEVNULL)
        lines = [ln.split("\t") for ln in (r.stdout or "").splitlines() if "\t" in ln]
        info["signed_in"] = r.returncode == 0 and bool(lines)
        for parts in lines:
            if parts[0].startswith("Gemini") and len(parts) >= 3:
                info["gemini_quota"].append("%s %s (resets %s)" % (parts[1].replace(" Remaining", ""), parts[2],
                                                                     parts[3] if len(parts) > 3 else "?"))
        if not lines:
            info["note"] = ((r.stderr or r.stdout).strip().splitlines() or ["no output"])[-1][:120]
    except Exception as e:  # timeout, auth prompt, old build
        info["note"] = "agy usage failed: %s" % type(e).__name__
    return info


def module_status():
    out = {m: importlib.util.find_spec(m) is not None for m in MODULES}
    browsers = any(os.path.isdir(p) for p in (os.path.join(HOME, "Library", "Caches", "ms-playwright"),
                                              os.path.join(HOME, ".cache", "ms-playwright")))
    return out, browsers


def skill_name(skill_md):
    """Frontmatter `name:` (folder names and skill names can differ)."""
    try:
        with open(skill_md, encoding="utf-8", errors="ignore") as fh:
            head = fh.read(600)
    except OSError:
        return None
    for line in head.splitlines()[1:12]:
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip().strip("'\"")
    return None


def find_skills(names):
    """Recursive, follows symlinks (skill folders are often symlinked), guarded against loops."""
    found, seen = {}, set()
    for root in SKILL_ROOTS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root, followlinks=True):
            real = os.path.realpath(dirpath)
            if real in seen or dirpath[len(root):].count(os.sep) > 5:
                dirnames[:] = []
                continue
            seen.add(real)
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("node_modules", "references",
                                                                                         "scripts", "assets")]
            if "SKILL.md" not in filenames:
                continue
            cands = {os.path.basename(dirpath), skill_name(os.path.join(dirpath, "SKILL.md")) or ""}
            for n in cands & set(names):
                found.setdefault(n, dirpath.replace(HOME, "~"))
    return found


def mcp_status():
    """Look for meshy (and other generator) MCP servers by NAME only."""
    hits = {"meshy": [], "other_generators": []}
    cj = os.path.join(HOME, ".claude.json")
    if os.path.exists(cj):
        try:
            with open(cj, encoding="utf-8") as fh:
                data = json.load(fh)
            names = list((data.get("mcpServers") or {}).keys())
            for proj in (data.get("projects") or {}).values():
                names += list((proj.get("mcpServers") or {}).keys())
            for n in set(names):
                if "meshy" in n.lower():
                    hits["meshy"].append("~/.claude.json:mcpServers." + n)
                elif any(k in n.lower() for k in ("fal", "replicate", "image", "flux", "ideogram", "video")):
                    hits["other_generators"].append("~/.claude.json:" + n)
        except Exception:
            pass
    hy = os.path.join(HOME, ".hermes", "config.yaml")
    if os.path.exists(hy):
        try:
            with open(hy, encoding="utf-8", errors="ignore") as fh:
                for i, line in enumerate(fh, 1):
                    if "meshy" in line.lower() and "key" not in line.lower():
                        hits["meshy"].append("~/.hermes/config.yaml:%d" % i)
        except Exception:
            pass
    plug = os.path.join(HOME, ".hermes", "plugins")
    if os.path.isdir(plug):
        for n in os.listdir(plug):
            if "meshy" in n.lower():
                hits["meshy"].append("~/.hermes/plugins/" + n)
    if os.path.exists(".mcp.json"):
        try:
            with open(".mcp.json", encoding="utf-8") as fh:
                for n in (json.load(fh).get("mcpServers") or {}):
                    if "meshy" in n.lower():
                        hits["meshy"].append("./.mcp.json:" + n)
        except Exception:
            pass
    return hits


def routes(keys, hf_file, clis, mods, browsers, skills, mcp, agy=None):
    k = {r["provider"]: r["status"] == "PRESENT" for r in keys}
    has = lambda c: bool(clis.get(c, {}).get("path"))  # noqa: E731
    agy = agy or {}
    agy_ok = bool(agy.get("path")) and agy.get("signed_in") is not False
    agy_txt = "agy subscription Nano Banana (Google AI plan quota, takes refs%s%s)" % (
        "; Gemini " + ", ".join(agy["gemini_quota"]) if agy.get("gemini_quota") else "",
        "; sign-in unverified" if agy.get("signed_in") is None else "")
    r = {}
    img = []
    if k["gemini"]:
        img.append("gemini API Nano Banana (paid, --yes-spend)")
    if agy_ok:
        img.append(agy_txt)
    if k["nvidia"]:
        img.append("nvidia FLUX (free)")
    img.append("hf Space FLUX.1-schnell (free, keyless, %s)" % (
        "HF_TOKEN quota" if k["hf"] else "anon quota; a token file exists, export HF_TOKEN for more" if hf_file
        else "anon quota"))
    if has("mflux-generate-z-image-turbo"):
        img.append("mflux local (free, Apple Silicon)")
    img += ["%s (paid, --yes-spend)" % p for p in ("openai", "fal") if k[p]]
    if has("agy") and not agy_ok:
        img.append("agy installed but not signed in: run `agy` once interactively (owner signs in)")
    if has("gemini"):
        img.append("gemini CLI present: not wired (consumer Google sign-in refused there since 2026-06; use agy)")
    r["image gen"] = img
    edit = ["%s (paid)" % p for p in ("gemini", "openai", "fal") if k[p]]
    if agy_ok:
        edit.insert(1 if k["gemini"] else 0, "agy (subscription quota, refs copied into its workspace)")
    r["image edit / with refs"] = edit or ["none by API -> describe the ref's lesson in words, or the owner pastes "
                                           "refs + prompt into the Gemini/ChatGPT app"]
    vid = []
    if k["gemini"]:
        vid.append("Gemini Omni (paid ~$0.07/s 720p)")
    if k["fal"]:
        vid.append("fal Seedance/Kling (paid)")
    if k["hf"] or hf_file:
        vid.append("HF ZeroGPU LTX image-to-video Space (free daily quota)")
    if has("ffmpeg"):
        vid.append("code-made motion: ffmpeg%s" % (" + huashu-motion" if "huashu-motion" in skills else ""))
    r["video"] = vid or ["none"]
    d3 = []
    if mcp["meshy"] or k["meshy"]:
        d3.append("Meshy (%s; credits)" % ("MCP" if mcp["meshy"] else "API key"))
    if k["fal"]:
        d3.append("fal Hunyuan3D/Rodin/Trellis (paid)")
    d3.append("community assets: Poly Haven / Kenney / Sketchfab CC0-CC BY%s" %
              (" (game-asset-sourcing)" if "game-asset-sourcing" in skills else ""))
    if has("blender"):
        d3.append("Blender headless (model/look-dev/render)")
    r["3D"] = d3
    au = []
    if k["elevenlabs"] or k["fal"]:
        au.append("ElevenLabs SFX/music (paid)")
    if k["gemini"]:
        au.append("Lyria 3.5 (paid $0.08/song)")
    au.append("licensed libraries (house file / FMA)%s" % (" + real-sound" if "real-sound" in skills else ""))
    if "earshot" in skills:
        au.append("earshot to judge the mix")
    r["audio"] = au
    qa = []
    qa.append("qa_gate OCR: %s" % ("tesseract" if has("tesseract") else "no tesseract -> text checks off"))
    if mods["playwright"] or (has("uv") and browsers):
        qa.append("refmatch/screens: playwright%s" % ("" if mods["playwright"] else " via `uv run --with playwright`"))
    elif has("uv"):
        qa.append("playwright: `uv run --with playwright playwright install chromium` first")
    else:
        qa.append("no playwright -> refmatch unavailable")
    r["QA"] = qa
    return r


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--skills", help="comma list of extra companion skill names to look for")
    a = ap.parse_args(argv)
    names = dict(COMPANIONS)
    for n in (a.skills or "").split(","):
        if n.strip():
            names.setdefault(n.strip(), "")
    keys, hf_file = key_status()
    clis = cli_status()
    mods, browsers = module_status()
    skills = find_skills(set(names))
    mcp = mcp_status()
    agy = agy_status(clis)
    rts = routes(keys, hf_file, clis, mods, browsers, skills, mcp, agy)
    data = {"keys": keys, "hf_token_file": hf_file, "clis": clis, "agy": agy, "python": sys.version.split()[0],
            "modules": mods, "playwright_browsers": browsers, "companion_skills": skills,
            "companion_missing": sorted(set(names) - set(skills)), "mcp": mcp, "routes": rts}
    if a.json:
        print(json.dumps(data, indent=2))
        return 0
    print("== keys (names only, values never read out)")
    for r in keys:
        print("  %-8s %-12s %-34s %s%s" % (r["status"], r["provider"], r["env"], r["unlocks"],
                                          "  [paid]" if r["paid"] else ""))
    print("  %-8s %-12s %s" % ("PRESENT" if hf_file else "absent", "hf-file", "~/.cache/huggingface/token (exists?)"))
    print("== CLIs")
    for c, v in clis.items():
        print("  %-8s %-30s %s" % ("ok" if v["path"] else "missing", c, v["version"]))
    uv = bool(clis["uv"]["path"])
    if agy["path"]:
        print("  agy route: signed_in=%s %s" % (agy["signed_in"], "; ".join(agy["gemini_quota"]) or agy.get("note", "")))
    print("== python %s modules in THIS interpreter%s" % (data["python"], " (uv installs each script's declared deps"
                                                           " on demand, so 'missing' here is fine)" if uv else ""))
    for m, ok in mods.items():
        print("  %-8s %s" % ("ok" if ok else ("via uv" if uv and m in ("PIL", "numpy", "playwright") else "missing"), m))
    print("  %-8s playwright browsers cache" % ("ok" if browsers else "missing"))
    print("== companion skills (optional boosters)")
    for n in sorted(names):
        print("  %-8s %-26s %s" % ("found" if n in skills else "-", n, skills.get(n, names[n])))
    print("== MCP / plugins")
    print("  meshy: %s" % (", ".join(mcp["meshy"]) or "not configured"))
    if mcp["other_generators"]:
        print("  other generator servers: %s" % ", ".join(mcp["other_generators"]))
    print("== routes available")
    for k, v in rts.items():
        print("  %-24s %s" % (k + ":", " | ".join(v)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
