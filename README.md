<div align="center">

# WhatsApp Text Analyzer

**WhatsApp NLP & Conversation Analytics**: a reproducible NLP pipeline and Streamlit dashboard for exported WhatsApp chats

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-3.x-150458?logo=pandas&logoColor=white)
![Plotly](https://img.shields.io/badge/charts-Plotly-3F4F75?logo=plotly&logoColor=white)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Data: fictional sample only](https://img.shields.io/badge/example%20data-fictional%20only-blue)

<img src="docs/images/overview.png" width="900" alt="Overview page of the dashboard, shown with the fictional sample chat">

<sub>Dashboard shown with the fictional sample chat. No real conversation is part of this repository.</sub>

</div>

An MSc Data Science project: a reproducible pipeline and a Streamlit dashboard that describe the language and activity structure of
an exported WhatsApp chat, with privacy-aware display and download. It is an academic project, not a commercial product.
(The repository is named `whatsapp-nlp-conversation-analytics`; "WhatsApp Text Analyzer" is the short display name of the same project.)

## Quick start

```bash
git clone https://github.com/abhishekvanahalli-bit/whatsapp-nlp-conversation-analytics.git
cd whatsapp-nlp-conversation-analytics
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

Then press **Load synthetic demo** in the sidebar to explore the dashboard with invented data, or upload your own export
(see [Supported WhatsApp formats](#7-supported-whatsapp-formats)). Requires Python 3.11 or newer.

> **Privacy first.** No real chat is part of this repository. All example data are **fictional**. A real chat you upload is processed
> in a temporary folder that is deleted afterwards; the dashboard shows only anonymised, display-filtered tables.

## 1. Problem statement

A WhatsApp export is a semi-structured text file mixing messages, system events, media placeholders, several scripts (English, Devanagari,
romanised text), repeated announcements and personal data. Typical "chat analysers" count words and senders without checking whether the
numbers mean anything. This project asks: **what can be described reliably about one exported chat, and what must be left out or
qualified?** Every analysis therefore carries its definition, its denominator and its limitation.

## 2. Objectives

1. Parse an export robustly (multi-line messages, system rows, placeholders, invisible marks) and validate the result.
2. Describe vocabulary with n-grams and TF-IDF, treating repeated messages explicitly instead of hiding their effect.
3. Describe conversation structure (activity, composition, repetition) with counts that reconcile with each other.
4. Describe writing systems (Script Mix) without claiming language identification.
5. Protect privacy in every displayed and downloadable table.
6. Make everything reproducible, tested and honest about limitations.

## 3. Key features

* Parser for two precisely defined export styles, bracketed and Android (see section 7), with data-quality checks.
* Unigrams, bigrams, trigrams (all messages vs unique texts), TF-IDF (two variants + stability diagnostic), Key Terms (coverage by distinct messages).
* Conversation analytics: row composition, daily activity, media/deleted/forwarded/link counts, repetition templates, hour/weekday/length tables, 28 reconciliation checks.
* Script Mix: Latin / Devanagari / mixed / other / no-letters per message (**script, not language**).
* Emoji analysis: which emoji occur, counted over all messages and over unique texts (descriptive; no sentiment is inferred).
* Optional Hindi/Marathi function-word list (off by default; hand-written, not validated).
* Streamlit dashboard (light, soft analytics design) with four pages, optional theme image, anonymised download.
* Command-line pipeline, synthetic fixtures, an automated test suite and an optional real-browser smoke test.

## 4. Architecture

```
upload (.txt)
   │  validate (type, size, UTF-8, format, date order, limits)         src/run_pipeline.py
   ▼
parse → preprocess → quality checks                                    src/preprocessor.py
   ▼
 n-grams ─ TF-IDF ─ Script Mix ─ Key Terms ─ conversation analytics    src/*_analysis.py, key_terms.py, conversation_analytics.py
   ▼   (temporary folder, deleted afterwards; only whitelisted tables are loaded)
display privacy filter                                                 src/display_privacy.py
   ▼
dashboard pages  ·  anonymised zip download                            app/, src/results_bundle.py
```

The dashboard is a presentation layer: it computes nothing itself. `scripts/run_full_pipeline.py` runs the same modules from the
command line and writes every output (including internal tables) to a folder you choose.

## 5. Installation

Developed and tested on Python 3.12 (Windows). Python 3.11 or newer is required (pandas 3 does not support older versions). Create an environment and install the runtime dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows;  source .venv/bin/activate on Linux/macOS
pip install -r requirements.txt   # pandas, numpy, streamlit, plotly, pillow
pip install -r requirements-dev.txt   # adds pytest and scikit-learn (tests / TF-IDF cross-check)
```

## 6. How to run

```bash
streamlit run app/streamlit_app.py                                   # dashboard
python scripts/run_full_pipeline.py --input data/sample_chat.txt --out results/latest --summary   # command line
python scripts/run_full_pipeline.py --input data/sample_chat.txt --out results/latest --indic-stopwords   # optional Hindi/Marathi list
python -m pytest -q                                                  # tests
python scripts/check_repo_privacy.py                                 # scan files Git would commit
```

**Upload a chat:** open the dashboard, use *Upload chat* in the sidebar (a `.txt` export in the supported format), or press
*Load synthetic demo* to see the dashboard with invented data. Only the current successful run is kept; a failed upload leaves the
previous run on screen with a short explanation.

**Dashboard pages**

| Page | Content |
|---|---|
| Overview | Four KPI cards, daily activity, message composition, key findings (only from the run's own tables), methods checklist |
| Conversation | Activity timeline, composition, repetition, hour-of-day and weekday charts, text-length table, metadata and participant counts |
| NLP Insights | Seven tabs: Unigrams, Bigrams, Trigrams, TF-IDF, Script Mix, Key Terms, Emoji, each with a short explanation and its limitation |
| Patterns | Repetition summary and anonymous "Template T1…" ids (message text is never shown) |

*Dashboard theme* (sidebar): optional PNG/JPG/WEBP image whose colours restyle the (always light and readable) interface. It lives only in the
browser session, is never stored, analysed or downloaded, and cannot change any result.

**Troubleshooting**

| Problem | Likely cause and fix |
|---|---|
| `ModuleNotFoundError` | The environment is not active or dependencies are missing: activate `.venv` and run `pip install -r requirements.txt`. |
| pip cannot find `pandas>=3.0` | Your Python is older than 3.11. Install Python 3.11+ (tested on 3.12) and recreate the environment. |
| "does not look like a supported WhatsApp export" | Only the two styles in section 7 are supported (bracketed, and Android `M/D/YY, H:MM AM/PM - Sender: message`). Day/Month dates, dotted `a.m./p.m.` and other layouts are rejected. |
| Port 8501 already in use | `streamlit run app/streamlit_app.py --server.port 8502` |
| Page stays blank for a few seconds on first start | Streamlit is still loading; wait and refresh. |
| `check_repo_privacy.py` reports findings | Read each file and line it lists. It is a safety net, not proof of safety; also read `git status` before committing. |

**Exporting your own chat:** in WhatsApp open the chat, then *More > Export chat > Without media*, and upload the resulting `.txt` in the dashboard.
Keep real exports on your own machine: `.gitignore` already excludes `data/chat.txt`, `chat.txt`, `WhatsApp Chat*` and `local_private/`.

## Screenshots

All screenshots use the **fictional** sample chat `data/sample_chat.txt` (12 invented participants); no real chat is shown.

**Overview**: KPI cards, daily activity, message composition, key terms, script mix, repetition and key findings.

<img src="docs/images/overview.png" width="900" alt="Overview page">

**Conversation**: activity timeline, composition, repetition, hour / weekday / text-length tables.

<img src="docs/images/conversation.png" width="900" alt="Conversation page">

**NLP Insights, TF-IDF**: distinctive terms in this chat, with a scores table and a reading guide.

<img src="docs/images/nlp_tfidf.png" width="900" alt="TF-IDF tab">

**Conversation, hour of day and weekday**: rows per hour (as recorded) and per weekday. With a short export this shows coverage, not a weekly habit.

<img src="docs/images/conversation_hours.png" width="900" alt="Hour-of-day chart">

<img src="docs/images/conversation_weekday.png" width="900" alt="Weekday chart">

**NLP Insights, Script Mix**: writing systems per message (Latin, Devanagari, mixed, none). This is script, not language.

<img src="docs/images/nlp_script_mix.png" width="900" alt="Script Mix tab">

**NLP Insights, Key Terms**: terms ranked by the number of distinct messages that contain them.

<img src="docs/images/nlp_key_terms.png" width="900" alt="Key Terms tab">

**NLP Insights, Emoji**: which emoji occur, over all messages and over unique texts only. Descriptive; no sentiment is inferred.

<img src="docs/images/nlp_emoji.png" width="900" alt="Emoji tab">

**Patterns**: repetition summary with anonymous "Template T1..." ids (message text is never shown).

<img src="docs/images/patterns.png" width="900" alt="Patterns page">

**Empty state**: what the dashboard shows before a chat is loaded, including the upload area.

<img src="docs/images/empty_state.png" width="900" alt="Empty state before a chat is loaded">

## Sample output

Values below are read from the fictional sample (`results/sample/`, also visible in the Overview screenshot), not from a real chat:

| Measure | Value |
|---|---|
| Parsed rows | 168 (1 header, 7 system, 160 participant messages) |
| Participant messages | 160: 143 text, 12 media, 5 deleted |
| Participants / active days | 12 / 13 |
| Script Mix of the 143 text messages | 103 Latin-only, 28 Devanagari-only, 2 mixed-script, 10 no alphabetic text |
| Repetition | 99 of 143 text messages repeat an earlier text (35 repeated templates) |
| Top key term (by distinct messages) | `please` (4 distinct messages) |
| Emoji | 15 occurrences of 5 distinct emoji in 12 text messages (10 are emoji-only); most used: 😀 (6 times in 3 messages, but only 1 unique text contains it) |

Running the pipeline from the command line writes every table to the folder you choose, for example
`python scripts/run_full_pipeline.py --input data/sample_chat.txt --out results/latest --summary`.

## 7. Supported WhatsApp formats

Two export styles are supported (details, placeholders and unsupported formats: [`docs/supported_formats.md`](docs/supported_formats.md)):

```
[M/D/YY, H:MM:SS AM/PM] Sender: message          bracketed style: Month/Day/Year, 12-hour clock, UTF-8 text
M/D/YY, H:MM AM/PM - Sender: message              Android style: 12-hour clock (seconds optional)
M/D/YYYY, HH:MM - Sender: message                 Android style: 24-hour clock, two- or four-digit year
```

An Android line is converted to the same internal timestamp as a bracketed line, so every analysis behaves the same for both.

**Not supported:** Day/Month/Year dates (rejected, never guessed), dotted `a.m./p.m.`, dotted or ISO dates, and any other layout. Android support was
verified **only on fictional fixtures** (including a test that rewrites three bracketed fixtures into Android style and checks identical results);
no real Android export was available, and iOS-style conventions were likewise verified only on fictional fixtures.
The app does not claim universal WhatsApp support.

## 8. NLP methodology (summary)

| Analysis | Input → output | Interpretation / limitation |
|---|---|---|
| Preprocessing | Lower-casing, invisible marks removed, whitespace tokens with punctuation stripped at the edges (ASCII and Unicode, e.g. the Devanagari danda), curly quotes normalised | Whitespace tokenisation; English stopwords by default (optional hand-written Hindi/Marathi list, not validated); no stemming, no language identification |
| N-grams | Counts per message (never across messages) for unigrams (stopwords removed), bigrams, trigrams; each counted over **all messages** and over **unique texts** | The ratio shows how much repetition inflates a count |
| TF-IDF | tf × (ln((1+N)/(1+df))+1), L2-normalised per message; primary (all) and sensitivity (unique) variants; leave-one-out stability diagnostic (full for ≤200 messages, otherwise sampled and labelled) | "Distinctive within this chat", not "important"; unstable for small N |
| Key Terms | Terms ranked by the number of distinct messages containing them | Coverage vs total frequency; descriptive |
| Script Mix | Unicode letter names → Latin / Devanagari / other per word; message classes and alternations | **Not language identification**: Devanagari may be Marathi or Hindi, Latin may be English or romanised text |
| Emoji | Rule-based extraction over Unicode ranges (skin tones, joined sequences, flags, keycaps); counted over all messages and over unique texts | Descriptive; **no sentiment or emotion is inferred**; very new emoji may be missed |
| Conversation analytics | Counts with explicit denominators, repetition by masked-template identity, zero-filled daily calendar | Descriptive; timestamps as recorded, time zone unknown; no per-participant comparison |

## 9. Privacy approach

* Phone numbers (international and local formats), links (including bare WhatsApp invite links), e-mail and web addresses are replaced by placeholders before any term is formed.
* Participants appear as `Participant_N`, assigned per run with no stored mapping. System-message text is reduced to four generic categories. Repeated texts are shown only as `Template T1…`.
* Terms occurring in only one message are hidden by default; terms that look like links, addresses or long digit runs are always dropped.
* Internal tables (`processed_chat.csv`, `analysis_corpus.csv`, `tfidf_terms_by_message.csv`, `key_terms.csv`) are never displayed or downloaded.
* **Privacy filtering is a precautionary display/download layer and is not a complete PII detector.** A name that occurs in several messages is still shown.

## 10. Testing

`python -m pytest -q` runs the whole suite: **355 tests, 355 passed, 0 failed, 0 skipped** on the final run with
`requirements-dev.txt` installed (without scikit-learn, 2 cross-check tests are skipped by design; `docs/final_verification.md` documents the earlier 304-test freeze). Generic tests use fictional chats in `tests/fixtures/`; an optional, local-only regression test for a private development chat is **not** part of the repository (it is git-ignored and skipped when `data/chat.txt` is absent). `scripts/browser_smoke_test.py` (optional, needs Playwright and Edge/Chromium)
drives the dashboard with the fictional chats and saves screenshots.

## 11. Limitations

* Only the formats in section 7 (Android support verified on fictional fixtures only); time zone unknown; day/month order cannot be verified when every value is 12 or below.
* English-only stopwords by default: Roman Hindi/Marathi and Devanagari function words can dominate rankings. The optional Hindi/Marathi list reduces this but is hand-written and not validated.
* Small chats give unstable rankings; the dashboard warns below 50 text messages.
* Pattern-based privacy masking can miss unusual formats; names in message text are not detected.
* The TF-IDF stability diagnostic is sampled above 200 messages; the default analysis limit is 1,000 text messages (configurable).
* Real iOS exports and very large chats were not verified. Visual checks were done in Microsoft Edge only.

## 12. Future work (not implemented)

Added after the project freeze (each separate from the validated core, with tests): Android-style export support, an optional Hindi/Marathi stopword list, and emoji analysis.

Sentiment and emotion analysis (a feasibility study found no verified model covering English + Hindi + Marathi + code-mixing; see `docs/emotion_sentiment_design.md`),
named-entity recognition, language identification, verification on real Android and iOS exports, a validated Marathi/Hindi stopword resource, reply-network analysis.

## 13. Project structure

```
app/                 Streamlit dashboard (streamlit_app.py, views.py, ui.py, charts.py, theme.py)
src/                 Pipeline modules, privacy filter, bundle builder, run manager, configuration
tests/               Test suite; tests/fixtures/ = fictional chats
scripts/             run_full_pipeline.py, generate_synthetic_fixtures.py, check_repo_privacy.py, browser_smoke_test.py, benchmark_pipeline.py
docs/                Design notes, supported formats, audit fixes, final verification; docs/images = README screenshots (fictional data)
notebooks/           Parsing and preprocessing walkthrough on the fictional sample
data/                sample_chat.txt (fictional); real exports stay local and are ignored by Git
results/             results/sample = output of the fictional sample; everything else ignored
report/              Final MSc report (DOCX and PDF) with its two figures; all results use the fictional sample
presentation/        Final 8-slide presentation (PPTX and PDF), its build script and the screenshot crops it uses (fictional data)
.streamlit/          Theme and server configuration
```

## 14. Example and synthetic data policy

All committed chats are invented: names such as "Alex Demo", numbers such as `+91 90000 12345`, links such as `example.com`. They are generated by
`scripts/generate_synthetic_fixtures.py` (fixed seeds) or written by hand. Never commit a real export, a screenshot of one, or a file derived
from one; `.gitignore` and `scripts/check_repo_privacy.py` guard this.

## Publishing your own copy to GitHub

1. Create an empty repository on GitHub (no README, no licence; they already exist here).
2. Run `python scripts/check_repo_privacy.py` and `git status`; confirm that no export, screenshot of a real chat, or `local_private/` file is listed.
3. Then connect and push:

```bash
git remote add origin https://github.com/<your-user>/<your-repo>.git
git push -u origin master
```

Use only screenshots taken with the fictional sample chat. Re-generate them with `python scripts/browser_smoke_test.py` (optional, needs Playwright and Edge or Chromium).

## 15. Academic project note

Prepared for an MSc Data Science programme. The scope is deliberately limited and descriptive. The results describe each uploaded chat only
and are not generalisable statements about people or groups. See `docs/` for the design notes and `docs/final_verification.md` for what was tested.

The final report is in `report/Final_Report_DRAFT.pdf` (editable source: `.docx`) and the presentation is in `presentation/`.
Both use only the fictional sample chat.

Licence: MIT (see `LICENSE`).
