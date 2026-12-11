"""Offline tests for scripts/load_brake.py and the heavy local paths that must call it."""
import os
import sys
from unittest import mock

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import load_brake as lb  # noqa: E402


def seq(*vals):
    it = iter(vals)
    return lambda: next(it)


def test_waits_while_load_is_high():
    sleeps = []
    w = lb.wait_for_load(14, poll=60, getload=seq(20.0, 15.5, 9.0), sleep=sleeps.append, log=lambda m: None)
    assert w == 120 and sleeps == [60, 60]


def test_calm_machine_starts_at_once():
    assert lb.wait_for_load(14, getload=seq(3.0), sleep=lambda s: pytest.fail("slept"), log=lambda m: None) == 0


def test_timeout_raises():
    with pytest.raises(TimeoutError):
        lb.wait_for_load(14, poll=30, timeout=60, getload=lambda: 30.0, sleep=lambda s: None, log=lambda m: None)


def test_env_limit_and_off_switch(monkeypatch):
    monkeypatch.setenv("NSS_LOAD_MAX", "40")
    assert lb.wait_for_load(getload=seq(30.0), sleep=lambda s: pytest.fail("slept"), log=lambda m: None) == 0
    monkeypatch.setenv("NSS_LOAD_MAX", "0")
    assert lb.wait_for_load(getload=lambda: 99.0, sleep=lambda s: pytest.fail("slept"), log=lambda m: None) == 0


def test_no_loadavg_never_blocks():
    assert lb.wait_for_load(1, getload=lambda: None, sleep=lambda s: pytest.fail("slept")) == 0


def test_cli_runs_command_after_wait(monkeypatch):
    monkeypatch.setattr(lb, "load1", lambda: 1.0)
    monkeypatch.setattr(lb.subprocess, "call", lambda cmd: 7 if cmd == ["echo", "hi"] else 0)
    assert lb.main(["--max", "14", "--", "echo", "hi"]) == 7
    monkeypatch.setattr(lb, "load1", lambda: 50.0)
    monkeypatch.setattr(lb.time, "sleep", lambda s: None)
    assert lb.main(["--max", "14", "--poll", "1", "--timeout", "2"]) == 3


def test_gen_image_local_provider_brakes_first():
    import gen_image as g
    order = []
    with mock.patch.object(g.load_brake, "wait_for_load", lambda *a, **k: order.append("brake") or 0), \
            mock.patch.object(g.subprocess, "run", side_effect=lambda *a, **k: order.append("run") or
                              mock.Mock(returncode=1, stderr="x", stdout="")):
        req = g.build_request("mflux", "z-image-turbo", "p", [], None, "1:1", 1, 3, None, None)
        with pytest.raises(g.GenError):
            g.run_provider("mflux", "z-image-turbo", req, 10)
    assert order[:2] == ["brake", "run"]


def test_studio_render_brakes_first(monkeypatch):
    import studio
    order = []
    monkeypatch.setattr(studio, "find_blender", lambda: "/x/blender")
    monkeypatch.setattr(studio.load_brake, "wait_for_load", lambda *a, **k: order.append("brake") or 0)
    monkeypatch.setattr(studio.subprocess, "call", lambda cmd: order.append("blender") or 0)
    assert studio.run_render(["--", "--model", "m.glb"]) == 0
    assert order == ["brake", "blender"]


def test_logo_lab_mflux_batch_brakes_first(tmp_path, monkeypatch):
    import logo_lab as L
    order = []
    monkeypatch.setattr(L, "mflux_python", lambda: "/x/python")
    monkeypatch.setattr(lb, "wait_for_load", lambda *a, **k: order.append("brake") or 0)

    def popen(*a, **k):
        order.append("mflux")
        raise RuntimeError("stop here")
    monkeypatch.setattr(L.subprocess, "Popen", popen)
    plan = [{"n": 1, "gen_seed": 1, "prompt": "p"}]
    with pytest.raises(RuntimeError):
        L.run_mflux_batch(plan, str(tmp_path), None, "512x512", lambda *a: None)
    assert order == ["brake", "mflux"]
