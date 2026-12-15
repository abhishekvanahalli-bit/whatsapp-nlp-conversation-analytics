"""Emoji analysis: extraction rules, all-vs-unique counting, reconciliation, pipeline and bundle integration."""

import io
import zipfile

import pandas as pd
import pytest

from helpers import fixture_bytes, outputs_for  # noqa: F401  (sets up sys.path for src/ and app/)
import emoji_analysis as em
import results_bundle
import run_pipeline as rp
from app_config import DEFAULT_CONFIG


@pytest.mark.parametrize("text,expected", [
    ("fun 😂😂 ok", ["😂", "😂"]),
    ("heart \u2764\ufe0f and \u2764", ["\u2764", "\u2764"]),              # with and without the variation selector: one emoji
    ("thumbs 👍\U0001F3FD done", ["👍\U0001F3FD"]),                         # skin tone stays part of the emoji
    ("family 👨\u200d👩\u200d👧 here", ["👨\u200d👩\u200d👧"]),             # joined sequence counts once
    ("flag 🇮🇳 yes", ["🇮🇳"]),
    ("keycaps 1\ufe0f\u20e3 2\u20e3", ["1\u20e3", "2\u20e3"]),
    ("sun \u2600\ufe0f tick \u2714\ufe0f arrow \u27a1\ufe0f", ["\u2600", "\u2714", "\u27a1"]),
    ("\u2b50 \u2728 \u2705 \u274c", ["\u2b50", "\u2728", "\u2705", "\u274c"]),
    ("", []),
])
def test_extraction(text, expected):
    assert em.extract_emojis(text) == expected


def test_ordinary_symbols_digits_and_devanagari_are_not_emoji():
    for text in ("stars \u2605 \u2606 tick \u2713 \u2717 arrows \u2192 \u2190 bullet \u2022 (c) \u00a9 \u2122 #1 2025 *bold*",
                 "कल मैच है ठीक", "plain words only", "<URL> <PHONE>"):
        assert em.extract_emojis(text) == [], text


def corpus(rows):
    return pd.DataFrame({"text_masked": [r[0] for r in rows], "is_repeat": [r[1] for r in rows]})


def test_counts_all_versus_unique_and_summary_reconcile():
    c = corpus([("great 😂", False), ("great 😂", True), ("great 😂", True), ("ok ❤️ 😂😂", False),
                ("😂", False), ("no emoji here", False)])
    counts, summary = em.build_emoji_tables(c)
    laugh = counts[counts["emoji"] == "😂"].iloc[0]
    assert (laugh["occurrences_all"], laugh["occurrences_unique"]) == (6, 4)
    assert (laugh["messages_containing"], laugh["unique_texts_containing"]) == (5, 3)
    assert laugh["repetition_ratio"] == 1.5 and laugh["name"] == "Face With Tears Of Joy"
    heart = counts[counts["emoji"].str.startswith("\u2764")].iloc[0]
    assert heart["emoji"] == "\u2764\ufe0f" and heart["occurrences_all"] == 1          # shown with the emoji selector
    assert list(counts["rank"]) == [1, 2] and counts.iloc[0]["emoji"] == "😂"
    m = dict(zip(summary["metric"], summary["value"]))
    assert m["text_messages"] == 6 and m["unique_texts"] == 4 and m["messages_with_emoji"] == 5
    assert m["emoji_only_messages"] == 1 and m["distinct_emoji"] == 2
    assert m["emoji_occurrences_all"] == 7 and m["emoji_occurrences_unique_texts"] == 5


def test_no_emoji_gives_empty_counts_and_zero_summary():
    counts, summary = em.build_emoji_tables(corpus([("hello there", False), ("hello there", True)]))
    assert counts.empty and list(counts.columns)[:2] == ["rank", "emoji"]
    m = dict(zip(summary["metric"], summary["value"]))
    assert m["messages_with_emoji"] == 0 and m["distinct_emoji"] == 0 and m["text_messages"] == 2


def test_sample_chat_results_and_committed_sample_outputs_agree():
    out = outputs_for("group_12.txt")
    counts = pd.read_csv(out / "emoji_counts.csv")
    assert not counts.empty and (counts["occurrences_unique"] <= counts["occurrences_all"]).all()
    committed = pd.read_csv(em.Path(__file__).resolve().parent.parent / "results" / "sample" / "emoji_counts.csv")
    assert counts.equals(committed)


def test_media_deleted_and_system_rows_never_contribute():
    out = outputs_for("media_deleted.txt")
    summary = dict(zip(*pd.read_csv(out / "emoji_summary.csv")[["metric", "value"]].T.values))
    n_text = int(pd.read_csv(out / "analytics_row_composition.csv").query("category == 'text'")["count"].iloc[0])
    assert summary["text_messages"] == n_text


def test_dashboard_pipeline_loads_emoji_tables_and_bundle_contains_them():
    r = rp.run_pipeline(fixture_bytes("group_12.txt"), "chat.txt", DEFAULT_CONFIG)
    assert {"emoji_counts", "emoji_summary"} <= set(r.tables)
    assert "Emoji analysis" in rp.STAGES and rp.STAGES.index("Key Terms") < rp.STAGES.index("Emoji analysis") \
        < rp.STAGES.index("Conversation analytics")
    with zipfile.ZipFile(io.BytesIO(results_bundle.build_bundle(r))) as z:
        names = set(z.namelist())
        assert {"emoji_counts.csv", "emoji_summary.csv"} <= names
        assert b"sender" not in z.read("emoji_counts.csv").lower()
