import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.optimizer.qualify import qualify
from sqlglot.optimizer.scope import traverse_scope

# The policy: what an agent may touch. Anything absent is refused.
CATALOG = {"public": {
    "orders":    {"id": "int", "customer_id": "int", "status": "text",
                  "total": "numeric", "created_at": "timestamptz"},
    "customers": {"id": "int", "name": "text", "region": "text"},
}}
FUNCTIONS = {"count", "sum", "avg", "min", "max", "coalesce", "round",
             "lower", "upper", "date_trunc", "cast", "case", "if", "and", "or",
             "exists", "current_date", "current_timestamp"}
CAST_TYPES = {"TEXT", "INT", "DECIMAL", "DATE", "TIMESTAMPTZ", "INTERVAL"}
FORBIDDEN = (exp.DML, exp.DDL, exp.Command, exp.Into, exp.Lock,
             exp.Operator)
MAX_ROWS = 1000


class Rejected(Exception):
    def __init__(self, code, detail, hint):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.hint = code, detail, hint


def guard(sql: str) -> str:
    """Return SQL that satisfies the policy, or raise Rejected."""
    # 1. Parse with the real dialect. Exactly one statement.
    try:
        statements = sqlglot.parse(sql, dialect="postgres")
    except SqlglotError as e:
        raise Rejected("PARSE_ERROR", str(e).split("\n")[0], "Fix the syntax.")
    if len(statements) != 1 or statements[0] is None:
        raise Rejected("NOT_ONE_STATEMENT", f"got {len(statements)}",
                       "Send one SELECT per call, without semicolons.")
    tree = statements[0]

    # 2. The root must be a query, and no node anywhere may write or lock.
    if not isinstance(tree, (exp.Select, exp.SetOperation)):
        raise Rejected("NOT_A_QUERY", type(tree).__name__, "Only SELECT is allowed.")
    for node in tree.walk():
        if isinstance(node, FORBIDDEN) and not isinstance(node, exp.Query):
            raise Rejected("FORBIDDEN_NODE", type(node).__name__,
                           "Use a plain read-only SELECT.")

    # 3. Functions are allowlisted by name. Schema-qualified calls are refused.
    for fn in tree.find_all(exp.Func):
        name = function_name(fn)
        if name not in FUNCTIONS or isinstance(fn.parent, exp.Dot):
            raise Rejected("FUNCTION_NOT_ALLOWED", name,
                           f"Allowed: {', '.join(sorted(FUNCTIONS))}.")
        if isinstance(fn, exp.Cast) and cast_type(fn) not in CAST_TYPES:
            raise Rejected("CAST_NOT_ALLOWED", fn.to.sql(dialect="postgres"),
                           f"Allowed: {', '.join(sorted(CAST_TYPES))}.")

    # 4. Resolve every table through its scope, so a CTE cannot lend its
    #    name to a real table elsewhere in the query.
    for scope in traverse_scope(tree):
        for source in scope.sources.values():
            if isinstance(source, exp.Table):
                check_table(source)

    # 5. Expand stars and bind columns against the policy, not the database.
    try:
        tree = qualify(tree, dialect="postgres", schema=CATALOG, db="public",
                       validate_qualify_columns=True)
    except SqlglotError as e:
        raise Rejected("COLUMN_NOT_ALLOWED", str(e).split("\n")[0],
                       "Use only the columns in the catalog.")
    for node in tree.walk():
        if isinstance(node, exp.TableColumn) or (
                isinstance(node, exp.Column) and isinstance(node.this, exp.Star)):
            raise Rejected("WHOLE_ROW_REFERENCE", node.sql(dialect="postgres"),
                           "Name the columns you need.")

    # 6. Cap the rows returned, then rebuild the SQL from the checked tree.
    if not has_small_limit(tree):
        tree = tree.limit(MAX_ROWS)
    return tree.sql(dialect="postgres", comments=False)


def function_name(fn):
    if isinstance(fn, exp.Anonymous):
        return fn.name.lower()
    if isinstance(fn, exp.TimestampTrunc):
        return "date_trunc"
    return fn.sql_name().lower()


def has_small_limit(tree):
    limit = tree.args.get("limit")
    value = limit.expression if isinstance(limit, exp.Limit) else None
    return isinstance(value, exp.Literal) and value.is_int \
        and int(value.name) <= MAX_ROWS


def cast_type(cast):
    kind = cast.to.this
    return getattr(kind, "name", str(kind)).upper()


def check_table(table):
    schema, name = table.db or "public", table.name
    if table.catalog or name not in CATALOG.get(schema, {}):
        raise Rejected("TABLE_NOT_ALLOWED", table.sql(dialect="postgres"),
                       f"Available: {', '.join(CATALOG['public'])}.")
    if table.alias_column_names:
        raise Rejected("COLUMN_ALIAS_LIST", table.sql(dialect="postgres"),
                       "Alias the table only, not its columns.")
