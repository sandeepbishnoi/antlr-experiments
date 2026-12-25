# sql-ast-guard

Checks SQL written by an AI agent before it reaches your database. It parses
the query, compares the syntax tree with an allowlist, and returns SQL rebuilt
from the checked tree.

This is the example code for the article "The AST as the safety layer for
agents". It's a teaching example, not production-ready security software.

## Run the tests

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Use it

```python
from guard import guard, Rejected

try:
    safe_sql = guard("SELECT * FROM customers")
except Rejected as e:
    print(e.code, e.detail, e.hint)
```

Run `safe_sql`, not the original text. Edit `CATALOG`, `FUNCTIONS` and
`CAST_TYPES` at the top of `guard.py` to match your own database.

## What it doesn't do

It can't stop expensive queries, and it can't see what a view does behind its
name. Always pair it with a database role that has narrow grants and a timeout.
The tests here cover the guard only, not the database role.
