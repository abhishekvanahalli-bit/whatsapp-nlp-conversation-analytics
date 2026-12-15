"""
Emoji analysis: which emoji occur in the text messages, and how much of that comes from repeated messages.

Design (same conventions as the other analyses, see docs/emoji_design.md):
- Corpus = the existing analysis corpus (ngram_analysis.build_analysis_corpus): conversational rows only, so media
  placeholders, deleted messages and system rows never contribute. processed_chat.csv is read only.
- No new dependency: emoji are found with a conservative regular expression over Unicode ranges. It recognises
  single emoji, skin-tone modifiers, joined (ZWJ) sequences such as family or profession emoji, flags (two regional
  indicators) and keycaps. Variation selectors (U+FE0F) are ignored when counting, so a heart typed with and without
  one is the same emoji. Ordinary symbols that are not emoji (stars used as bullets, check marks, arrows, plain
  (c)/(R)/TM signs) are NOT counted unless followed by the emoji variation selector.
- Every emoji is counted two ways, like n-grams: over ALL messages (repetitions included) and over UNIQUE texts
  (each distinct masked text once), so the effect of repeated messages stays visible.
- Descriptive only: no sentiment, emotion or intent is inferred from an emoji.
- Emoji carry no names, numbers or links, so (unlike terms) no single-message hiding is applied; senders are never
  part of the output.

Outputs (results_dir): emoji_counts.csv, emoji_summary.csv.
"""

import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from csv_io import read_csv_typed  # noqa: E402
from ngram_analysis import PROCESSED_CSV, RESULTS_DIR, build_analysis_corpus  # noqa: E402

OUTPUT_FILES = ("emoji_counts.csv", "emoji_summary.csv")
VS16, ZWJ = "️", "‍"

# Characters that are emoji on their own (default emoji presentation, or pictographs).
_PICTOGRAPHS = (
    "\U0001F300-\U0001FAFF"                      # symbols & pictographs, emoticons, transport, supplemental, extended-A
    "\U0001F004\U0001F0CF\U0001F18E\U0001F191-\U0001F19A\U0001F201\U0001F21A\U0001F22F"
    "\U0001F232-\U0001F236\U0001F238-\U0001F23A\U0001F250\U0001F251"
    "⌚⌛⏩-⏬⏰⏳◽◾☔☕♈-♓♿⚓⚡"
    "⚪⚫⚽⚾⛄⛅⛎⛔⛪⛲⛳⛵⛺⛽"
    "✅✊✋✨❌❎❓-❕❗➕-➗➰➿⬛⬜⭐⭕"
)
# Typed often without the variation selector, so accepted on their own.
_COMMON_TEXT_STYLE = "❤☺✌"
# Text-style symbols that count as emoji ONLY with the emoji variation selector.
_NEEDS_VS16 = (
    "©®‼⁉™ℹ↔-↙↩↪⌨⏏⏭-⏯⏱⏲⏸-⏺Ⓜ"
    "▪▫▶◀◻◼☀-☄☎☑☘☝☠☢☣☦☪☮☯"
    "☸-☹♀♂♟♠♣♥♦♨♻♾⚒⚔-⚗⚙⚛⚜⚠"
    "⚧⚰⚱⛈⛏⛑⛓⛩⛰⛱⛴⛷-⛹✂✈✉✍✏✒"
    "✔✖✝✡✳✴❄❇❣➡⤴⤵⬅-⬇〰〽㊗㊙"
)
_MODIFIER = "[\U0001F3FB-\U0001F3FF]"
_UNIT = (f"(?:[{_PICTOGRAPHS}{_COMMON_TEXT_STYLE}]|[{_NEEDS_VS16}]{VS16})(?:{VS16}|{_MODIFIER})?")
EMOJI_RE = re.compile(
    "[\U0001F1E6-\U0001F1FF]{2}"                                  # flag: two regional indicators
    f"|[0-9#*]{VS16}?⃣"                                       # keycap
    f"|{_UNIT}(?:{ZWJ}{_UNIT})*"                                   # emoji, modifiers, joined sequences
)


def canonical(sequence):
    """Grouping key: the sequence without variation selectors (a heart with and without U+FE0F is one emoji)."""
    return sequence.replace(VS16, "")


def extract_emojis(text):
    """All emoji in `text`, in order, repeats kept, as canonical keys."""
    return [canonical(m.group(0)) for m in EMOJI_RE.finditer(text or "")]


def display_form(key):
    """The glyph to show: single text-style symbols get the emoji variation selector so they render as emoji."""
    return key + VS16 if len(key) == 1 and ord(key) < 0x10000 else key


_NAME_OVERRIDES = {"\u2764": "Red Heart"}          # the Unicode name of U+2764 is "Heavy Black Heart"


def emoji_name(key):
    """Unicode name for a single emoji or a flag or keycap; empty for sequences and modifiers (the glyph is shown)."""
    if len(key) == 1:
        return _NAME_OVERRIDES.get(key) or unicodedata.name(key, "").title()
    if len(key) == 2 and all(0x1F1E6 <= ord(c) <= 0x1F1FF for c in key):
        return "Flag " + "".join(chr(ord(c) - 0x1F1E6 + 65) for c in key)
    if key.endswith("⃣") and len(key) == 2:
        return "Keycap " + key[0]
    return ""


def build_emoji_tables(corpus):
    """(counts, summary) from the analysis corpus (columns text_masked and is_repeat)."""
    texts = corpus["text_masked"].fillna("").tolist()
    unique_mask = (~corpus["is_repeat"].astype(bool)).tolist()
    per_message = [extract_emojis(t) for t in texts]

    occ_all, occ_unique, msg_all, msg_unique = Counter(), Counter(), Counter(), Counter()
    for emojis, is_unique in zip(per_message, unique_mask):
        occ_all.update(emojis)
        msg_all.update(set(emojis))
        if is_unique:
            occ_unique.update(emojis)
            msg_unique.update(set(emojis))

    rows = []
    for key in occ_all:
        ratio = occ_all[key] / occ_unique[key] if occ_unique[key] else None
        rows.append({"emoji": display_form(key), "name": emoji_name(key),
                     "occurrences_all": occ_all[key], "occurrences_unique": occ_unique[key],
                     "messages_containing": msg_all[key], "unique_texts_containing": msg_unique[key],
                     "repetition_ratio": round(ratio, 2) if ratio else None})
    columns = ["emoji", "name", "occurrences_all", "occurrences_unique", "messages_containing",
               "unique_texts_containing", "repetition_ratio"]
    counts = pd.DataFrame(rows, columns=columns)
    counts = counts.sort_values(["occurrences_all", "messages_containing", "emoji"],
                                ascending=[False, False, True]).reset_index(drop=True)
    counts.insert(0, "rank", range(1, len(counts) + 1))

    n_text, n_unique = len(texts), sum(unique_mask)
    with_emoji = sum(1 for e in per_message if e)
    emoji_only = sum(1 for t, e in zip(texts, per_message) if e and not EMOJI_RE.sub("", t).replace(VS16, "").strip())
    summary = pd.DataFrame([
        ("text_messages", n_text),
        ("unique_texts", n_unique),
        ("messages_with_emoji", with_emoji),
        ("unique_texts_with_emoji", sum(1 for e, u in zip(per_message, unique_mask) if e and u)),
        ("emoji_only_messages", emoji_only),
        ("emoji_occurrences_all", sum(occ_all.values())),
        ("emoji_occurrences_unique_texts", sum(occ_unique.values())),
        ("distinct_emoji", len(occ_all)),
    ], columns=["metric", "value"])

    # reconciliation, in the style of the other analyses: raise AssertionError (nothing is written) on a mismatch
    assert int(counts["occurrences_all"].sum()) == sum(len(e) for e in per_message)
    assert int(counts["occurrences_unique"].sum()) == sum(len(e) for e, u in zip(per_message, unique_mask) if u)
    assert with_emoji <= n_text and emoji_only <= with_emoji
    assert (counts["messages_containing"] <= max(n_text, 1)).all()
    assert (counts["unique_texts_containing"] <= counts["messages_containing"]).all()
    return counts, summary


def run_emoji(processed_csv=PROCESSED_CSV, results_dir=RESULTS_DIR):
    corpus = build_analysis_corpus(read_csv_typed(processed_csv))
    counts, summary = build_emoji_tables(corpus)
    out = Path(results_dir)
    counts.to_csv(out / "emoji_counts.csv", index=False, encoding="utf-8")
    summary.to_csv(out / "emoji_summary.csv", index=False, encoding="utf-8")
    return counts, summary
