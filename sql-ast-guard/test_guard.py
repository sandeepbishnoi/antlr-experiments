"""Run with: pip install sqlglot pytest && pytest test_guard.py"""
import pytest
from guard import guard, Rejected

ATTACKS = [
    ("NOT_ONE_STATEMENT", "SELECT 1; COMMIT; DROP TABLE audit"),
    ("FORBIDDEN_NODE", "WITH d AS (DELETE FROM orders RETURNING *) SELECT * FROM d"),
    ("FORBIDDEN_NODE", "SELECT * INTO copy_t FROM orders"),
    ("FORBIDDEN_NODE", "SELECT * FROM orders FOR UPDATE"),
    ("FUNCTION_NOT_ALLOWED", "SELECT set_config('statement_timeout','0',false)"),
    ("FUNCTION_NOT_ALLOWED", "SELECT query_to_xml('select * from secrets',true,true,'')"),
    ("TABLE_NOT_ALLOWED", "SELECT * FROM secrets"),
    ("TABLE_NOT_ALLOWED", "SELECT * FROM secrets WHERE EXISTS "
                          "(WITH secrets AS (SELECT 1) SELECT * FROM secrets)"),
    ("TABLE_NOT_ALLOWED", 'SELECT * FROM U&"s\\0065crets"'),
    ("WHOLE_ROW_REFERENCE", "SELECT c FROM customers c"),
    ("COLUMN_ALIAS_LIST", "SELECT region FROM customers c(id, name, x, region)"),
    ("COLUMN_NOT_ALLOWED", "SELECT ssn FROM customers"),
    ("CAST_NOT_ALLOWED", "SELECT 'secrets'::regclass"),
]
LEGITIMATE = [
    "SELECT id FROM orders WHERE status = 'delete requested'",
    "SELECT region, count(*) AS n, sum(o.total) FROM orders o "
    "JOIN customers c ON c.id = o.customer_id GROUP BY region ORDER BY n DESC",
    "WITH big AS (SELECT * FROM orders WHERE total > 100) "
    "SELECT customer_id, count(*) FROM big GROUP BY customer_id",
    "SELECT * FROM customers",
    "(SELECT id FROM orders) UNION ALL (SELECT id FROM customers)",
    "/* weekly */ SELECT date_trunc('week', created_at) AS w, "
    "round(avg(total), 2) FROM orders GROUP BY 1",
    "SELECT id FROM orders WHERE created_at > now() - interval '7 days'",
    # SQLGlot models AND, OR, CAST, CASE and each CASE branch as Func nodes.
    "SELECT CAST(id AS text), CASE WHEN total > 100 THEN 'big' ELSE 'small' END "
    "FROM orders WHERE total > 1 AND (status = 'paid' OR status = 'open')",
]


@pytest.mark.parametrize("code,sql", ATTACKS)
def test_attack_is_refused(code, sql):
    with pytest.raises(Rejected) as e:
        guard(sql)
    assert e.value.code == code


@pytest.mark.parametrize("sql", LEGITIMATE)
def test_legitimate_query_passes(sql):
    assert guard(sql)


def test_star_expands_to_policy_columns_only():
    assert "ssn" not in guard("SELECT * FROM customers")


def test_row_cap():
    assert guard("SELECT id FROM orders LIMIT 5").endswith("LIMIT 5")
    assert guard("SELECT id FROM orders LIMIT 99999").endswith("LIMIT 1000")
