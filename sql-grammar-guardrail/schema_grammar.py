"""Build a small SELECT grammar from a schema. The schema is the policy."""

SCHEMA = {
    "orders": ["id", "customer_id", "status", "total"],
    "customers": ["id", "name", "region"],
}

KEYWORDS = "SELECT FROM WHERE AND ORDER BY LIMIT COUNT".split()
SYMBOLS = {"COMMA": ",", "STAR": "*", "LPAR": "(", "RPAR": ")",
           "EQ": "=", "LT": "<", "GT": ">"}


def terminals(schema):
    columns = sorted({c for cols in schema.values() for c in cols})
    lines = [f'{k}: "{k}"' for k in KEYWORDS]
    lines += [f'{name}: "{text}"' for name, text in SYMBOLS.items()]
    lines += [f'T_{t.upper()}: "{t}"' for t in schema]
    lines += [f'C_{c.upper()}: "{c}"' for c in columns]
    lines += ["NUMBER: /[0-9]{1,6}/", "%ignore / +/"]
    return "\n".join(lines)


def loose_grammar(schema=SCHEMA):
    """Any known column with any known table."""
    columns = sorted({c for cols in schema.values() for c in cols})
    return f"""
start: SELECT items FROM table where? order? limit?
items: item (COMMA item)*
item: column | COUNT LPAR STAR RPAR
where: WHERE test (AND test)*
test: column (EQ | LT | GT) NUMBER
order: ORDER BY column
limit: LIMIT NUMBER
table: {" | ".join("T_" + t.upper() for t in schema)}
column: {" | ".join("C_" + c.upper() for c in columns)}
{terminals(schema)}
"""


def strict_grammar(schema=SCHEMA):
    """Each table only with its own columns.

    The column list comes before the table name, so the parser must not commit
    to a table too early. Writing the list as one right-recursive rule per
    table keeps both options open until a column or the table name decides.
    """
    rules = ["start: SELECT (" + " | ".join(f"{t}_query" for t in schema) + ")"]
    for t, cols in schema.items():
        items = [f"C_{c.upper()}" for c in cols] + ["COUNT LPAR STAR RPAR"]
        options = [f"{i} COMMA {t}_query" for i in items]
        options += [f"{i} FROM T_{t.upper()} {t}_where? {t}_order? limit?"
                    for i in items]
        rules += [
            f"{t}_query: " + "\n    | ".join(options),
            f"{t}_where: WHERE {t}_test (AND {t}_test)*",
            f"{t}_test: {t}_column (EQ | LT | GT) NUMBER",
            f"{t}_order: ORDER BY {t}_column",
            f"{t}_column: " + " | ".join(f"C_{c.upper()}" for c in cols),
        ]
    rules.append("limit: LIMIT NUMBER")
    return "\n".join(rules) + "\n" + terminals(schema)
