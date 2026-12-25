# sql-grammar-guardrail

Uses a SQL parser to decide which tokens a language model may write next, so
it can't produce invalid SQL. This is the example code for the article "Your
SQL parser is now an LLM guardrail".

It's a teaching example with a tiny grammar, not production software. There is
no real language model here. A stand-in picks tokens at random, which is a
tougher test of the grammar.

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python experiment.py
pytest
```

The experiment and the tests take around 20 seconds each.

## Results

1,000 queries per row, run in SQLite, with random seed 1:

| Setup | Ran | Unknown column | Syntax error | Unfinished | Not a query |
| --- | --- | --- | --- | --- | --- |
| No guardrail | 0 | 0 | 862 | 128 | 10 |
| Loose grammar | 397 | 603 | 0 | 0 | 0 |
| Strict grammar | 1,000 | 0 | 0 | 0 | 0 |
| Strict grammar, 20-token cap | 123 | 0 | 0 | 877 | 0 |

## Files

- `schema_grammar.py` builds the loose and strict grammars from a schema
- `guardrail.py` works out which tokens are allowed next
- `experiment.py` runs the comparison above
- `test_guardrail.py` holds the tests

The parser is Lark, not ANTLR. Lark can pause partway through a query and list
what it would accept next, which is what this needs.

## What it doesn't do

Valid SQL can still be the wrong query. Check queries before you run them (see
`../sql-ast-guard`) and use a database role with narrow permissions.
