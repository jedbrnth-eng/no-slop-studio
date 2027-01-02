"""video_prompt_check: each rule has a prompt that trips it and one that doesn't."""
import itertools
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import video_prompt_check as vpc  # noqa: E402

GOOD = """9:16, 10 seconds, two shots joined by one hard cut. No music: real sounds only.
Hard requirements: 1. Exactly one kettle. 2. The lid stays on.
@Image1 is the cook: take the face and the apron, nothing else.
@Image2 is the kitchen: take the room and its daylight only, not the framing.
Camera: handheld by someone standing at the door.
SHOT 1 (0-4 s). Wide. The cook lifts the kettle.
SHOT 2 (4-10 s). Close on the spout. Steam starts at 6 s.
Last frame: the spout dead centre, steam still rising.
Negative: no second person, no text.
"""


def rules(text, level=None, **kw):
    return {r for l, r, _ in vpc.check(text, **kw) if level in (None, l)}


def times(text):
    return [(x["n"], x["start"], x["end"]) for x in vpc.timeline(text)]


def test_complete_brief_is_clean():
    assert vpc.check(GOOD, refs=2, seconds=10) == []


def test_template_parses_and_only_lacks_content():
    text = vpc.load(os.path.join(ROOT, "templates", "directed-video.md"))
    assert len(vpc.timeline(text)) == 2
    assert rules(text, "FAIL", refs=2, seconds=10) == set()


@pytest.mark.parametrize("old,new", [
    ("SHOT 2 (4-10 s)", "SHOT 2 (5-10 s)"),      # gap
    ("SHOT 2 (4-10 s)", "SHOT 2 (3-10 s)"),      # overlap
    ("SHOT 2 (4-10 s)", "SHOT 2 (4-9 s)"),       # short of the clip length
    ("SHOT 2 (4-10 s)", "SHOT 2 (4-2 s)"),       # backwards
    ("SHOT 1 (0-4 s)", "SHOT 1 (1-4 s)"),        # does not start at zero
])
def test_bad_timing_fails(old, new):
    assert "timing" in rules(GOOD.replace(old, new), "FAIL", refs=2)


@pytest.mark.parametrize("heading", ["SHOT 2 (4-10 s)", "=== SHOT 2 \u2014 4.0 to 10.0s \u2014 CLOSE ===", "## Shot 2: 4\u201310 sec",
                                     "[SHOT 2: 4-10 s]", "- SHOT 2 (4-10 s)", "**SHOT 2** (4-10 secs)", "SHOT 2 (4-10 second)",
                                     "SHOT 2 \u2014 " + "a long description of the frame " * 3 + "(4-10 s)"])
def test_heading_styles(heading):
    text = GOOD.replace("SHOT 2 (4-10 s)", heading)
    assert times(text) == [(1, 0.0, 4.0), (2, 4.0, 10.0)]


def test_timeline_without_shot_headings_is_checked():
    text = "One continuous shot, 10 seconds.\n0-4s: she sits.\n6-10s: she stands."
    assert "timing" in rules(text, "FAIL")
    assert "timing" not in rules(text.replace("6-10s", "4-10s"), "FAIL")


def test_range_in_prose_is_not_a_shot_time():
    text = GOOD.replace("Wide. The cook", "Wide. " + "x" * 70 + " between 2-3 s the cook")
    assert times(text)[0] == (1, 0.0, 4.0)


def test_refs():
    assert "refs" in rules(GOOD, "FAIL", refs=3)       # third picture has no job
    assert "refs" in rules(GOOD, "FAIL", refs=1)       # second picture isn't attached
    assert "refs" not in rules(GOOD)                   # unknown count: can't judge
    assert "refs" in rules("A cat walks.", "FAIL", refs=1)
    assert "ref-role" in rules(GOOD.replace("take the face and the apron, nothing else", "the cook"), refs=2)
    assert vpc.tags("@Image 1 and <<<image_2>>> and <<<image_3") == {1, 2}


def test_length_limit():
    long = GOOD + "x" * 15000
    assert "length" in rules(long, "FAIL", refs=2)
    assert "length" not in rules(long, refs=2, limit=0)
    edge = GOOD + "x" * (15000 - len(GOOD))
    assert "length" not in rules(edge, refs=2)


@pytest.mark.parametrize("line,rule", [
    ("Camera: handheld by someone standing at the door.\n", "camera"),
    ("Last frame: the spout dead centre, steam still rising.\n", "ending"),
    ("Hard requirements: 1. Exactly one kettle. 2. The lid stays on.\n", "hard-rules"),
])
def test_missing_line_warns(line, rule):
    assert rule in rules(GOOD.replace(line, ""), "WARN", refs=2)


def test_sound_light_and_cuts_warn():
    assert "sound" in rules(GOOD.replace(" No music: real sounds only.", ""), refs=2)
    assert "light" in rules(GOOD.replace("daylight", "shape"), refs=2)
    assert "cuts" in rules(GOOD.replace("two shots joined by one hard cut", "two shots"), refs=2)


def test_ban_list_neither_satisfies_nor_trips():
    bans = "Negative: no fisheye, no Nike logo, no tripod.\n- no dust motes\n"
    text = GOOD.replace("Negative: no second person, no text.\n", bans)
    assert vpc.check(text, refs=2) == []
    assert "camera" in rules(text.replace("Camera: handheld by someone standing at the door.\n", ""), refs=2)


def test_ban_list_in_the_middle_keeps_what_follows():
    text = GOOD.replace("Negative: no second person, no text.\n", "")
    text = text.replace("Camera:", "Negative: no text.\nCamera:")
    assert vpc.check(text, refs=2) == []


def test_brands_and_traps():
    bad = GOOD.replace("handheld", "GoPro fisheye handheld")
    assert {"brands", "trap-word"} <= rules(bad, "WARN", refs=2)
    assert "brands" not in rules(GOOD.replace("kettle", "canonical kettle"), refs=2)


def test_cli(tmp_path):
    good, bad, md = tmp_path / "a.txt", tmp_path / "b.txt", tmp_path / "c.md"
    good.write_text(GOOD)
    bad.write_text(GOOD.replace("(4-10 s)", "(5-10 s)"))
    md.write_text("# notes, 99 seconds\n```text\n" + GOOD + "```\n")
    out = tmp_path / "qa" / "r.json"
    assert vpc.main([str(good), str(md), "--refs", "2", "--json", str(out)]) == 0
    assert {v["status"] for v in json.loads(out.read_text()).values()} == {"PASS"}
    assert vpc.main([str(good), str(bad), "--refs", "2"]) == 1
    assert vpc.main([str(tmp_path / "none.txt")]) == 2
    empty = tmp_path / "e.txt"
    empty.write_text("  ")
    assert vpc.main([str(empty)]) == 1


def test_shot_without_a_time_fails():
    assert "timing" in rules(GOOD.replace("SHOT 2 (4-10 s).", "SHOT 2.").replace("SHOT 1 (0-4 s)", "SHOT 1 (0-10 s)"), "FAIL", refs=2)


def test_sentence_about_a_shot_is_not_a_heading():
    for line in ("- Shot 1 holds wide for 0-4 s without panning.\n", "Shot 1 stays wide for 0-4 s.\n"):
        assert vpc.check(GOOD.replace("SHOT 1 (0-4 s)", line + "SHOT 1 (0-4 s)"), refs=2, seconds=10) == []


def with_beats(*beats):
    return GOOD.replace("SHOT 2 (4-10 s). Close on the spout. Steam starts at 6 s.\n",
                        "SHOT 2 (4-10 s). Close on the spout.\n" + "".join(f"{b}: steam.\n" for b in beats))


@pytest.mark.parametrize("beats,level", [
    (("4-7 s", "7-10 s"), None),          # counted from the clip's start
    (("0-3 s", "3-6 s"), None),           # counted from the shot's start
    (("4-7 s", "7-12 s"), "FAIL"),        # past the end
    (("4-7 s", "6-10 s"), "FAIL"),        # overlap
    (("4-3 s",), "FAIL"),                 # backwards
    (("4-6 s", "7-10 s"), "WARN"),        # a second nobody described
])
def test_beats_inside_a_shot(beats, level):
    found = {l for l, r, _ in vpc.check(with_beats(*beats), refs=2) if r == "beats"}
    assert found == ({level} if level else set())


@pytest.mark.parametrize("first", [
    "9:16, a 1990s kitchen, 10 seconds, two shots joined by one hard cut. No music.",
    "A cook in her 30s. 10 seconds, two shots joined by one hard cut. No music.",
    "Two shots joined by one hard cut at 4 s, 10 seconds total. No music.",
    "Two shots joined by one hard cut after 4 seconds, 10s. No music.",
    "Two shots joined by one hard cut: a 4-second wide and a 6-second close-up. No music.",
])
def test_other_numbers_in_the_header_are_not_the_length(first):
    assert "timing" not in rules(first + "\n" + GOOD.split("\n", 1)[1], refs=2)


def test_stated_length_that_disagrees_fails():
    assert "timing" in rules(GOOD.replace("10 seconds", "15 seconds"), "FAIL", refs=2)
    assert "length-unknown" in rules(GOOD.replace("10 seconds, ", "a 1990s look, "), "WARN", refs=2)


def test_untagged_picture_warns_and_broken_tag_fails():
    assert rules(GOOD.replace("@Image2", "Image 2"), refs=2) == {"tag"}
    assert "refs" in rules(GOOD.replace("@Image2", "<<<image_2"), "FAIL", refs=2)


def test_ban_list_as_prose_and_negative_space():
    text = GOOD.replace("Negative: no second person, no text.\n", "Negative:\nDo not add a GoPro angle,\nnever a fisheye.\n")
    assert vpc.check(text, refs=2) == []
    kept = GOOD.replace("Camera: handheld", "Negative space on the left. Camera: handheld")
    assert vpc.check(kept, refs=2) == []


def test_longest_block_in_markdown_is_the_prompt(tmp_path):
    p = tmp_path / "a.md"
    p.write_text("```yaml\nmodel: x\n```\n\n```text\n" + GOOD + "```\n")
    assert vpc.load(str(p)) == GOOD.strip()


def test_several_lengths_ask_for_seconds_instead_of_guessing():
    text = GOOD.replace("10 seconds", "10 seconds, a 4 second hold")
    assert rules(text, refs=2) == {"length-unknown"}
    assert vpc.check(text, refs=2, seconds=10) == []
    assert "timing" in rules(text, "FAIL", refs=2, seconds=4)


@pytest.mark.parametrize("rule", ["* Shot 1, Shot 2 keep the same apron.", "- Shot 1: same apron as shot 2.",
                                  "- Shot 2 (4-10 s): steam must show."])
def test_rules_that_name_a_shot_are_not_extra_shots(rule):
    assert vpc.check(GOOD.replace("SHOT 1 (0-4 s)", rule + "\nSHOT 1 (0-4 s)"), refs=2, seconds=10) == []


def test_timed_sound_cues_do_not_belong_to_the_last_shot():
    text = GOOD.replace("Last frame:", "SOUND:\n0-4 s: hum.\n4-10 s: steam.\nLast frame:")
    assert vpc.check(text, refs=2, seconds=10) == []


def test_numbered_beats_are_read():
    assert "beats" in rules(with_beats("1. 4-7 s", "2. 6-12 s"), "FAIL", refs=2)
    assert vpc.check(with_beats("1. 4-7 s", "2. 7-10 s"), refs=2) == []


def untimed(one, two):
    head, tail = GOOD.split("SHOT 1")[0], "Last frame" + GOOD.split("Last frame")[1]
    return head + "SHOT 1. Wide.\n" + one + "\nSHOT 2. Close.\n" + two + "\n" + tail


@pytest.mark.parametrize("one,two,bad", [
    ("0-2 s: a.\n2-4 s: b.", "4-10 s: c.", False),
    ("0-4 s: a.", "0-6 s: c.", False),                    # each shot on its own clock
    ("0-2 s: a.\n5-3 s: b.", "6-15 s: c.", True),
    ("0-4 s: a.", "6-10 s: c.", True),
])
def test_times_only_on_the_beats(one, two, bad):
    assert bool(rules(untimed(one, two), "FAIL", refs=2, seconds=10)) == bad


@pytest.mark.parametrize("text", ["A small photo 2 inches wide hangs there.", "<<<image 2 is the kitchen."])
def test_lookalike_words_do_not_count_as_the_reference(text):
    prompt = GOOD.replace("@Image2 is the kitchen: take the room and its daylight only, not the framing.", text + " Daylight.")
    assert "refs" in rules(prompt, "FAIL", refs=2)


@pytest.mark.parametrize("label", ["Framing: close.", "Mechanism: left hand.", "Camera: still.", "Wrong if: a sink shows.",
                                   "Beats:", "Action:", "Sound: hiss."])
def test_labels_inside_a_shot_keep_its_beats(label):
    shot = "SHOT 2 (4-10 s). Close on the spout.\n"
    bad, good = with_beats("4-7 s", "6-12 s"), with_beats("4-7 s", "7-10 s")
    assert "beats" in rules(bad.replace(shot, shot + label + "\n"), "FAIL", refs=2, seconds=10)
    assert vpc.check(good.replace(shot, shot + label + "\n"), refs=2, seconds=10) == []


@pytest.mark.parametrize("label", ["SOUND (no music):", "Sound:", "## Sound", "AUDIO: real only."])
@pytest.mark.parametrize("cue", ["- Shot 1 (0-4 s): hum.\n- Shot 2 (4-10 s): steam.", "Shot 1 (0-2 s): hum.\nShot 2 (5-6 s): hiss.",
                                 "0-4 s: hum.\n4-10 s: steam."])
def test_sound_cues_after_the_shots(label, cue):
    text = with_beats("4-7 s", "7-10 s").replace("Last frame:", f"{label}\n{cue}\nLast frame:")
    assert vpc.check(text, refs=2, seconds=10) == []


def test_rule_with_part_of_a_shot_before_the_shots():
    text = GOOD.replace("SHOT 1 (0-4 s)", "- Shot 1 (0-2 s): hands stay on the lid.\nSHOT 1 (0-4 s)")
    assert vpc.check(text, refs=2, seconds=10) == []


def test_sections_between_shots_do_not_hide_the_next_shot():
    text = GOOD.replace("SHOT 2 (4-10 s)", "SOUND: hum.\nSHOT 2 (5-10 s)")
    assert "timing" in rules(text, "FAIL", refs=2, seconds=10)


def test_shots_numbered_out_of_order_in_time_fail():
    text = GOOD.replace("SHOT 1 (0-4 s)", "SHOT 1 (6-10 s)").replace("SHOT 2 (4-10 s)", "SHOT 2 (0-6 s)")
    assert "timing" in rules(text, "FAIL", refs=2, seconds=10)


HEADINGS = ["SHOT {n} ({a}-{b} s). Close.", "## Shot {n}: {a}\u2013{b} sec", "[SHOT {n}: {a}-{b} s]",
            "**SHOT {n}** \u2014 {a} to {b} seconds", "- SHOT {n} ({a}-{b} s). Close.", "=== SHOT {n} \u2014 CLOSE ({a}-{b} s) ==="]
RULE_LINES = ["", "- Shot 1: same apron as shot 2.", "- Shot 2 (4-10 s): steam must show.", "* Shot 1, Shot 2 match."]
INSIDE = ["", "Camera stays locked on her hands.", "Light catches the lid.", "Framing: tight.", "CAMERA: macro, locked off.",
          "Sound: hiss.", "Beats:"]
CUES = ["SOUND: steam only, no music.", "SOUND (no music):\n- Shot 1 (0-4 s): hum.\n- Shot 2 (4-10 s): hiss.",
        "Performance: small.\nSound: no music.\n0-4 s: hum.\n4-10 s: hiss.", "## Sound\n0-4 s: hum.\n4-10 s: no music."]
BEATS = ["{a}-{b} s: steam.", "- {a}-{b} s: steam.", "1. {a}-{b} s: steam."]
FAULTS = {"none": ((0, 4), (4, 10), (4, 7), (7, 10)), "gap": ((0, 4), (5, 10), (5, 7), (7, 10)),
          "overlap": ((0, 4), (3, 10), (3, 7), (7, 10)), "short": ((0, 4), (4, 9), (4, 7), (7, 9)),
          "beat past the end": ((0, 4), (4, 10), (4, 7), (7, 12)), "beat overlap": ((0, 4), (4, 10), (4, 7), (6, 10))}


def test_every_layout_with_every_fault():
    """Layouts a template user mixes freely. Single examples kept missing combinations."""
    wrong = []
    for head, rule, inside, cue, beat in itertools.product(HEADINGS, RULE_LINES, INSIDE, CUES, BEATS):
        for fault, (one, two, b1, b2) in FAULTS.items():
            text = "\n".join(x for x in (
                "9:16, 10 seconds, two shots joined by one hard cut at 4 s.", "HARD REQUIREMENTS", "1. Exactly one kettle.", rule,
                "PICTURES", "@Image1 is the cook: take the face, nothing else.", "CAMERA: handheld from the door.",
                "LIGHT: daylight from the window.", head.format(n=1, a=one[0], b=one[1]), "She lifts the lid.",
                head.format(n=2, a=two[0], b=two[1]), inside, beat.format(a=b1[0], b=b1[1]), beat.format(a=b2[0], b=b2[1]),
                cue, "LAST FRAME: the spout, centred.", "Negative: no text.") if x)
            found = vpc.check(text, refs=1, seconds=10)
            failed = any(level == "FAIL" for level, _, _ in found)
            if failed != (fault != "none"):
                wrong.append((fault, head, rule, inside, cue, beat, found))
    assert not wrong, f"{len(wrong)} wrong, first: {wrong[0]}"
