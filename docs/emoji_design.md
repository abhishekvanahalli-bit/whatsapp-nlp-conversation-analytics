# Emoji analysis

An additive analysis (added after the project freeze, separate from the validated modules). It answers one descriptive question:
**which emoji occur in the text messages, and how much of that comes from repeated messages?** It does not interpret emoji.

## What is computed (`src/emoji_analysis.py`)

| Output | Content |
|---|---|
| `emoji_counts.csv` | One row per distinct emoji: `occurrences_all` (every message, repeats included), `occurrences_unique` (each distinct masked text once), `messages_containing`, `unique_texts_containing`, `repetition_ratio` (= all / unique), and the Unicode `name` where there is a single one. Ranked by `occurrences_all`, then `messages_containing`, then the emoji itself, so ties are deterministic. |
| `emoji_summary.csv` | `text_messages`, `unique_texts`, `messages_with_emoji`, `unique_texts_with_emoji`, `emoji_only_messages`, `emoji_occurrences_all`, `emoji_occurrences_unique_texts`, `distinct_emoji`. |

The corpus is the existing analysis corpus (`ngram_analysis.build_analysis_corpus`): participant text messages only. Media placeholders,
deleted messages and system rows never contribute, and "all" versus "unique" follows the same repeat definition as the n-grams (identical masked text).

## How emoji are recognised

No emoji library is used (no new dependency). A conservative rule over Unicode ranges recognises single emoji, skin-tone modifiers,
joined (ZWJ) sequences such as family emoji, flags (two regional indicators) and keycaps. The variation selector U+FE0F is ignored when
counting, so a heart typed with and without it is one emoji. Symbols that are **not** emoji by default (stars used as bullets, check
marks, arrows, `(c)`, `TM`) count only when followed by the emoji variation selector. The rule is unit-tested on these cases
(`tests/test_emoji_analysis.py`).

## Limits

* Descriptive only. **No sentiment, emotion or intent is inferred from an emoji** (the project's sentiment/emotion work remains a documented
  feasibility study, not an implementation).
* The rule is a snapshot of Unicode ranges: very new emoji, and emoji built from sequences it does not know, may be missed or split.
  Unusual sequences are counted by what the rule recognises, with no claim of completeness.
* Emoji appearance differs between devices; only the code points are analysed.
* Small chats give small counts; one repeated message can dominate (which is exactly what the "unique texts" column shows).
* Privacy: emoji contain no names, numbers or links, so no single-message hiding is applied (unlike terms). Senders are never part of the output.

## Where it appears

Pipeline stage "Emoji analysis" (`run_pipeline.STAGES`, `pipeline_steps.STEPS`), dashboard tab *NLP Insights > Emoji* (summary figures, a bar chart
comparing all messages with unique texts, a table, and the standard explanation panel), and two files in the anonymised download.
