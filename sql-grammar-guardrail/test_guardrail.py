"""Run with: pip install -r requirements.txt && pytest"""
import pytest

from experiment import RUNS, VOCABULARY, run
from guardrail import END, Guardrail
from schema_grammar import loose_grammar, strict_grammar

LOOSE, STRICT = Guardrail(loose_grammar()), Guardrail(strict_grammar())


def after(rail, text):
    state = rail.advance(rail.start(), text)
    assert state is not None, f"{text!r} should be a valid prefix"
    return rail.allowed(state, VOCABULARY)


@pytest.mark.parametrize("text", [
    "SELECT id FROM orders",
    "SELECT COUNT(*) FROM customers",
    "SELECT id, total FROM orders WHERE total > 42 AND id < 7 ORDER BY id LIMIT 7",
])
def test_valid_queries_are_accepted(text):
    assert END in after(STRICT, text)


@pytest.mark.parametrize("text", [
    "DROP", "DELETE", "SELECT email", "SELECT id FROM secrets", "SELECT id;",
    "SELECT id FROM orders;", "SELECT id FROM orders --", "SELECTid", "SELECT  id",
])
def test_forbidden_text_cannot_be_written(text):
    assert STRICT.advance(STRICT.start(), text) is None


def test_half_written_words_are_followed_to_the_end():
    assert after(STRICT, "SELECT id FROM cust") == ["omers", "omer", "o"]


def test_strict_grammar_ties_columns_to_tables():
    assert LOOSE.advance(LOOSE.start(), "SELECT status FROM customers")
    assert STRICT.advance(STRICT.start(), "SELECT status FROM customers") is None
    assert STRICT.advance(STRICT.start(), "SELECT id FROM customers WHERE status") is None


def test_cannot_stop_early():
    assert END not in after(STRICT, "SELECT id FROM orders WHERE")


def test_every_finished_strict_query_runs():
    results, _ = run(STRICT)
    assert results["ran"] + results["unfinished"] == RUNS


def test_loose_grammar_never_makes_a_syntax_error():
    results, _ = run(LOOSE)
    assert results["syntax error"] == 0 and results["unknown column"] > 0
