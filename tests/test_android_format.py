"""Android-style export support ("M/D/YY, H:MM AM/PM - Sender: text" and 24-hour variants).

Verified on FICTIONAL fixtures only: no real Android export was available. The design rule is that an Android
line is converted to the same canonical date/time strings as a bracketed line, so every later check behaves
identically, and Day/Month files are rejected rather than guessed."""

import re

import pytest

from helpers import FIXTURES, fixture_bytes  # noqa: F401  (sets up sys.path for src/)
import preprocessor as pp
import run_pipeline as rp
from app_config import DEFAULT_CONFIG

BRACKET = re.compile(r"^\[(\d{1,2}/\d{1,2}/\d{2}), (\d{1,2}):(\d{2}):(\d{2}) ([AP]M)\] (.*)$")


def parse_text(tmp_path, text):
    p = tmp_path / "chat.txt"
    p.write_text(text, encoding="utf-8")
    return pp.parse_chat(p)


def to_android(text, seconds=True, hour24=False):
    """Rewrite a bracketed fixture in Android style (the line shape is the only thing that changes)."""
    out = []
    for line in text.split("\n"):
        m = BRACKET.match(line.lstrip(pp._INVISIBLE_CHARS))
        if not m:
            out.append(line)
            continue
        date, hh, mm, ss, mer, rest = m.groups()
        rest = rest.lstrip(pp._INVISIBLE_CHARS)
        if rest.startswith("- "):
            rest = rest[2:]
        if hour24:
            h = int(hh) % 12 + (12 if mer == "PM" else 0)
            clock = f"{h:02d}:{mm}" + (f":{ss}" if seconds else "")
        else:
            clock = f"{hh}:{mm}" + (f":{ss}" if seconds else "") + f" {mer}"
        out.append(f"{date}, {clock} - {rest}")
    return "\n".join(out)


@pytest.mark.parametrize("fixture", ["one_to_one.txt", "group_12.txt", "media_deleted.txt"])
@pytest.mark.parametrize("style", [dict(), dict(hour24=True)])
def test_android_rewrite_parses_identically_to_the_bracketed_original(tmp_path, fixture, style):
    original = (FIXTURES / fixture).read_text(encoding="utf-8")
    entries_a, fail_a = parse_text(tmp_path, original)
    entries_b, fail_b = parse_text(tmp_path, to_android(original, **style))
    keep = ("date_str", "time_str", "sender", "message_type", "message")
    # the untimed bracketed header has no Android counterpart in this rewrite; compare the timestamped rows
    rows_a = [{k: e[k] for k in keep} for e in entries_a if e["date_str"]]
    rows_b = [{k: e[k] for k in keep} for e in entries_b if e["date_str"]]
    assert rows_a == rows_b and rows_a
    assert fail_a == [] and not [f for f in fail_b if f[0] > 1]


def test_24_hour_clock_converts_midnight_noon_and_evening(tmp_path):
    entries, _ = parse_text(tmp_path, "3/10/25, 00:05 - A: x\n3/10/25, 12:30 - A: y\n3/10/25, 23:59 - A: z\n3/10/25, 13:00 - A: w\n")
    assert [e["time_str"] for e in entries] == ["12:05:00 AM", "12:30:00 PM", "11:59:00 PM", "1:00:00 PM"]


def test_12_hour_clock_with_lowercase_and_narrow_space(tmp_path):
    entries, _ = parse_text(tmp_path, "3/10/25, 9:05\u202fpm - A: x\n3/10/25, 12:00 am - A: y\n")
    assert [e["time_str"] for e in entries] == ["9:05:00 PM", "12:00:00 AM"]


def test_four_digit_year_is_canonicalised_and_only_2000s_are_accepted(tmp_path):
    entries, _ = parse_text(tmp_path, "3/10/2025, 09:05 - A: x\n")
    assert entries[0]["date_str"] == "3/10/25"
    entries, _ = parse_text(tmp_path, "3/10/1999, 09:05 - A: x\n")
    assert not [e for e in entries if e["date_str"]]          # not a timestamped row (kept as the untimed header)


@pytest.mark.parametrize("line", ["3/10/25, 25:00 - A: x", "3/10/25, 13:00 PM - A: x", "3/10/25, 0:30 AM - A: x",
                                  "3/10/25, 9:75 AM - A: x", "3/10/25, 9:05:99 AM - A: x"])
def test_impossible_clock_values_are_not_a_line_start(tmp_path, line):
    entries, _ = parse_text(tmp_path, line + "\n")
    assert not [e for e in entries if e["date_str"]]


def test_user_and_system_rows_and_continuation_lines(tmp_path):
    entries, failures = parse_text(tmp_path, (FIXTURES / "android_12h.txt").read_text(encoding="utf-8"))
    assert failures == []
    kinds = [e["message_type"] for e in entries]
    assert kinds[:3] == ["system", "system", "system"] and kinds.count("user") == 13
    multi = next(e for e in entries if e["message"].startswith("yes at five"))
    assert multi["message"].endswith("\nand the tickets for the match")          # continuation joined, one message
    assert multi["line_end"] == multi["line_start"] + 1


def test_a_bracketed_file_with_android_looking_message_lines_stays_bracketed(tmp_path):
    text = ("[3/10/25, 9:00:00 AM] Ann: first\n[3/10/25, 9:01:00 AM] Ann: second\n[3/10/25, 9:02:00 AM] Bob: third\n"
            "3/10/25, 9:05 AM - not a new row, a pasted line\n")
    entries, _ = parse_text(tmp_path, text)
    assert len(entries) == 3 and "pasted line" in entries[-1]["message"]


@pytest.mark.parametrize("name", ["android_12h.txt", "android_24h.txt"])
def test_android_fixtures_run_the_whole_pipeline(name):
    result = rp.run_pipeline(fixture_bytes(name), name, DEFAULT_CONFIG)
    assert result.info["n_text_messages"] >= 7


@pytest.mark.parametrize("text,code", [
    ("25/09/2025, 14:11 - Ann: hello there\n26/09/2025, 14:12 - Bob: hi all\n", "date_order_unsupported"),
    ("13/14/2025, 14:11 - Ann: hello there\n", "date_order_inconsistent"),
])
def test_android_day_month_files_are_rejected_not_guessed(text, code):
    with pytest.raises(rp.UserFacingError) as e:
        rp.run_pipeline(text.encode("utf-8"), "chat.txt", DEFAULT_CONFIG)
    assert e.value.code == code


def test_unsupported_android_variants_are_still_rejected():
    for text in ("9/13/26, 2:12 p.m. - Ann: hello there\n9/13/26, 2:13 p.m. - Bob: hi\n",      # dotted a.m./p.m.
                 "13.09.2026, 14:12 - Ann: hello there\n13.09.2026, 14:13 - Bob: hi\n",         # dotted dates
                 "2026-09-13, 14:12 - Ann: hello there\n"):                                     # ISO dates
        with pytest.raises(rp.UserFacingError) as e:
            rp.run_pipeline(text.encode("utf-8"), "chat.txt", DEFAULT_CONFIG)
        assert e.value.code == "unsupported_format"
