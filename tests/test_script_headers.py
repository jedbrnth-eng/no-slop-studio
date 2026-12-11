"""Every PEP 723 script header that pulls playwright pins the version the browser cache was installed for,
so `uv run` never resolves a newer playwright that wants a Chromium build this machine does not have."""
import glob
import os
import re

SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
PIN = "playwright==1.65.3"


def header_deps(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r"(?ms)^# /// script\n(.*?)^# ///", text)
    if not m:
        return []
    d = re.search(r"dependencies\s*=\s*\[(.*?)\]", m.group(1), flags=re.S)
    return re.findall(r'"([^"]+)"', d.group(1)) if d else []


def test_playwright_pinned_in_every_header():
    seen = {}
    for p in sorted(glob.glob(os.path.join(SCRIPTS, "*.py"))):
        for dep in header_deps(p):
            if re.match(r"playwright\b", dep):
                seen[os.path.basename(p)] = dep
    assert {"competitors.py", "inspo.py"} <= set(seen), seen
    bad = {k: v for k, v in seen.items() if v != PIN}
    assert not bad, bad


def test_install_hints_use_the_pin():
    for p in sorted(glob.glob(os.path.join(SCRIPTS, "*.py"))):
        for line in open(p, encoding="utf-8"):
            if re.search(r"--with playwright(?!==)\b", line):
                raise AssertionError(f"{os.path.basename(p)}: unpinned hint: {line.strip()}")
