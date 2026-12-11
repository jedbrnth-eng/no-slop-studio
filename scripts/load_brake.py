#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""load_brake: wait while the machine is busy before a heavy local job (local image models, Blender, renders).

  uv run scripts/load_brake.py                         wait until the 1-min load is <= 14, then exit 0
  uv run scripts/load_brake.py --max 10 --timeout 600  give up (exit 3) after 10 minutes
  uv run scripts/load_brake.py -- blender -b ...       wait, then run the command (exit code passes through)

Why: two heavy GPU/CPU jobs at once can freeze a laptop hard enough to need a forced restart, which loses
unsaved and unpushed work. Waiting costs minutes. Heavy paths in this repo call wait_for_load() themselves
(gen_image.py local providers, studio.py render).

The limit comes from --max, else $NSS_LOAD_MAX, else 14. NSS_LOAD_MAX=0 turns the brake off.
"""
import argparse
import os
import subprocess
import sys
import time

DEFAULT_MAX = 14.0


def load1():
    """The 1-minute load average, or None where the OS has none (Windows)."""
    try:
        return os.getloadavg()[0]
    except (AttributeError, OSError):
        return None


def limit_from_env(default=DEFAULT_MAX):
    v = os.environ.get("NSS_LOAD_MAX")
    try:
        return float(v) if v not in (None, "") else default
    except ValueError:
        return default


def wait_for_load(max_load=None, poll=60.0, timeout=None, label="heavy job", getload=None, sleep=None,
                  log=None):
    """Block while the 1-min load is above max_load. Returns seconds waited (0 when it was already calm),
    or raises TimeoutError after `timeout` seconds. max_load <= 0 disables the brake."""
    max_load = limit_from_env() if max_load is None else float(max_load)
    log = log or (lambda m: print(m, file=sys.stderr, flush=True))
    getload = getload or load1  # looked up at call time so tests and callers can patch them
    sleep = sleep or time.sleep
    if max_load <= 0:
        return 0.0
    waited = 0.0
    while True:
        cur = getload()
        if cur is None or cur <= max_load:
            if waited:
                log(f"load_brake: load {cur:.1f} <= {max_load:g}; starting {label} after {waited:.0f}s")
            return waited
        if timeout is not None and waited >= timeout:
            raise TimeoutError(f"load still {cur:.1f} > {max_load:g} after {waited:.0f}s; {label} not started")
        log(f"load_brake: 1-min load {cur:.1f} > {max_load:g}; waiting {poll:g}s before {label}")
        sleep(poll)
        waited += poll


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = []
    if "--" in argv:
        i = argv.index("--")
        argv, cmd = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--max", type=float, default=None, help="1-min load ceiling (default $NSS_LOAD_MAX or 14)")
    ap.add_argument("--poll", type=float, default=60.0, help="seconds between checks (default 60)")
    ap.add_argument("--timeout", type=float, default=None, help="give up after this many seconds (exit 3)")
    a = ap.parse_args(argv)
    try:
        wait_for_load(a.max, a.poll, a.timeout, label=" ".join(cmd[:2]) or "the job")
    except TimeoutError as e:
        print(f"load_brake: {e}", file=sys.stderr)
        return 3
    if cmd:
        return subprocess.call(cmd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
