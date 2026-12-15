"""Optional Hindi/Marathi function-word list: off by default (results unchanged), consistent when switched on."""

import dataclasses
import json
import shutil
import tempfile
from pathlib import Path

import pandas as pd
import pytest

from helpers import FIXTURES, ROOT, outputs_for, fixture_bytes
import ngram_analysis as ng
import pipeline_steps as ps
import run_pipeline as rp
from app_config import DEFAULT_CONFIG, AppConfig
from preprocessor import STOPWORDS
from stopwords_indic import EXCLUDED_ON_PURPOSE, HINDI_MARATHI_STOPWORDS


def test_list_is_clean_and_keeps_ambiguous_words_out():
    assert len(HINDI_MARATHI_STOPWORDS) > 150
    assert not (HINDI_MARATHI_STOPWORDS & EXCLUDED_ON_PURPOSE)
    for w in HINDI_MARATHI_STOPWORDS:
        assert w == w.strip() and w == w.lower() and ng.strip_token_edges(w) == w, w
    assert not (set(w for w in HINDI_MARATHI_STOPWORDS if w.isascii()) & STOPWORDS)     # no overlap with the English list
    assert {"hai", "nahi", "है", "आहे"} <= HINDI_MARATHI_STOPWORDS
    assert not {"match", "practice", "call", "मैच", "कल", "आज"} & HINDI_MARATHI_STOPWORDS     # content words stay


def test_default_is_english_only_and_the_option_is_off():
    assert AppConfig().indic_stopwords is False and DEFAULT_CONFIG.indic_stopwords is False
    assert ng.remove_stopwords(["hai", "kya", "match", "है"]) == ["hai", "kya", "match", "है"]
    assert ng.stopwords_for() is STOPWORDS
    assert ng.remove_stopwords(["hai", "kya", "match", "है"], ng.stopwords_for(True)) == ["match"]


def test_env_flag_is_parsed_as_a_boolean():
    assert AppConfig.from_env({"WA_INDIC_STOPWORDS": "1"}).indic_stopwords is True
    assert AppConfig.from_env({"WA_INDIC_STOPWORDS": "false"}).indic_stopwords is False
    assert AppConfig.from_env({"WA_INDIC_STOPWORDS": "0"}).indic_stopwords is False


@pytest.mark.parametrize("name", ["analysis_corpus.csv", "ngram_unigrams.csv", "ngram_bigrams.csv",
                                  "ngram_script_diagnostics.csv", "tfidf_top_terms.csv", "key_terms.csv"])
def test_default_run_is_identical_to_the_committed_sample_results(name):
    out = outputs_for("group_12.txt")
    assert pd.read_csv(out / name).equals(pd.read_csv(ROOT / "results" / "sample" / name))
    assert not (out / ng.STOPWORD_MODE_FILE).exists()


@pytest.fixture(scope="module")
def indic_out():
    out = Path(tempfile.mkdtemp(prefix="wa_indic_"))
    try:
        ps.run_all_steps(FIXTURES / "group_12.txt", out, indic_stopwords=True)     # key-terms cross-check must still pass
        yield out
    finally:
        shutil.rmtree(out, ignore_errors=True)


def test_switched_on_removes_function_words_but_keeps_content_words(indic_out):
    default = pd.read_csv(outputs_for("group_12.txt") / "ngram_unigrams.csv")
    indic = pd.read_csv(indic_out / "ngram_unigrams.csv")
    gone = HINDI_MARATHI_STOPWORDS & set(default["ngram"])
    assert gone, "the fictional sample should contain some Hindi/Marathi function words"
    assert not (HINDI_MARATHI_STOPWORDS & set(indic["ngram"]))
    assert set(indic["ngram"]) == set(default["ngram"]) - HINDI_MARATHI_STOPWORDS
    assert (indic_out / ng.STOPWORD_MODE_FILE).read_text(encoding="utf-8") == ng.MODE_INDIC


def test_switched_on_is_reflected_in_tfidf_and_key_terms_and_their_metadata(indic_out):
    tfidf = pd.read_csv(indic_out / "tfidf_top_terms.csv")
    keyt = pd.read_csv(indic_out / "key_terms.csv")
    for table in (tfidf, keyt):
        assert not (HINDI_MARATHI_STOPWORDS & set(table["term"]))
    meta = json.loads((indic_out / "tfidf_run_metadata.json").read_text(encoding="utf-8"))
    assert "Hindi/Marathi" in meta["vocabulary"] and "not validated" in meta["vocabulary"]
    default_meta = json.loads((outputs_for("group_12.txt") / "tfidf_run_metadata.json").read_text(encoding="utf-8"))
    assert default_meta["vocabulary"].endswith("no Marathi/Hindi stopword list")


def test_script_mix_and_conversation_counts_do_not_depend_on_the_option(indic_out):
    base = outputs_for("group_12.txt")
    for name in ("script_mix_summary.csv", "analytics_row_composition.csv", "analytics_repetition_summary.csv"):
        assert pd.read_csv(base / name).equals(pd.read_csv(indic_out / name)), name


def test_dashboard_pipeline_honours_the_config_flag():
    on = rp.run_pipeline(fixture_bytes("group_12.txt"), "chat.txt", dataclasses.replace(DEFAULT_CONFIG, indic_stopwords=True))
    off = rp.run_pipeline(fixture_bytes("group_12.txt"), "chat.txt", DEFAULT_CONFIG)
    assert not (HINDI_MARATHI_STOPWORDS & set(on.tables["ngram_unigrams"]["ngram"]))
    assert HINDI_MARATHI_STOPWORDS & set(off.tables["ngram_unigrams"]["ngram"])
