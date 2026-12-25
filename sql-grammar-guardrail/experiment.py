"""Give a 'model' that picks tokens at random to each guardrail."""
import random
import sqlite3
from collections import Counter

from guardrail import END, Guardrail, generate
from schema_grammar import SCHEMA, loose_grammar, strict_grammar

# Pieces of words, like a real model's tokens. Some should never get through.
VOCABULARY = [
    "SEL", "ECT", "FR", "OM", "WH", "ERE", "AND", "ORD", "ER", "BY", "LIM", "IT",
    "COUNT", "cust", "omers", "omer", "_id", "ord", "ers", "id", "na", "me",
    "reg", "ion", "sta", "tus", "tot", "al", " ", ",", "*", "(", ")",
    "=", "<", ">", "1", "7", "42", "DROP", "DELETE", "TABLE", "email", "secrets",
    ";", "--", "'", END,
]
# Real vocabularies include single characters, so a word can always be finished.
VOCABULARY += list("abcdefghijklmnopqrstuvwxyz_ABCDEFGHIJKLMNOPQRSTUVWXYZ")
RUNS = 1000


def database():
    db = sqlite3.connect(":memory:")
    for table, columns in SCHEMA.items():
        db.execute(f"CREATE TABLE {table} ({', '.join(columns)})")
    return db


def outcome(db, sql, finished):
    if not finished:
        return "unfinished"
    try:
        cursor = db.execute(sql)
        return "ran" if cursor.description else "not a query"
    except sqlite3.Error as e:
        message = str(e)
        return "unknown column" if "no such column" in message else (
            "syntax error" if "syntax" in message or "incomplete" in message
            or "unrecognized" in message else message)


def no_guardrail(rng, max_tokens=200):
    text = ""
    for _ in range(max_tokens):
        token = rng.choice(VOCABULARY)
        if token == END:
            return text, True
        text += token
    return text, False


def run(guardrail, max_tokens=200, seed=1):
    rng, db, results, samples = random.Random(seed), database(), Counter(), []
    for _ in range(RUNS):
        sql, finished = (generate(guardrail, rng.choice, VOCABULARY, max_tokens)
                         if guardrail else no_guardrail(rng, max_tokens))
        result = outcome(db, sql, finished)
        results[result] += 1
        samples.append((result, sql))
    return results, samples


if __name__ == "__main__":
    loose, strict = Guardrail(loose_grammar()), Guardrail(strict_grammar())
    for label, rail, cap in [("no guardrail", None, 200), ("loose grammar", loose, 200),
                             ("strict grammar", strict, 200),
                             ("strict grammar, 20-token cap", strict, 20)]:
        results, _ = run(rail, cap)
        print(f"{label:30}", dict(results))
