import sqlglot
from sqlglot import exp

DEFAULT_ROW_LIMIT = 200
MAX_ROW_LIMIT = 500

BLOCKED_FUNCTIONS = {
    "read_csv", "read_csv_auto", "read_parquet", "read_json", "read_json_auto",
    "read_text", "read_blob", "glob", "copy", "attach", "detach", "export_database",
    "import_database", "pragma", "call", "system", "getenv", "current_setting",
}

BLOCKED_NODE_TYPES = (
    exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Create, exp.Alter,
    exp.Command, exp.Copy, exp.LoadData, exp.Transaction, exp.Commit, exp.Rollback,
    exp.Set, exp.Use, exp.Pragma, exp.Attach, exp.Detach,
)


def validate_read_only_sql(sql: str, allowed_tables: set[str] | None = None) -> tuple[bool, str, str]:
    """Validate LLM-generated SQL via sqlglot AST inspection (DuckDB dialect).
    Returns (is_valid, safe_sql_or_empty, error_message).
    """
    cleaned = (sql or "").strip()
    if not cleaned:
        return False, "", "SQL query is empty."

    try:
        statements = sqlglot.parse(cleaned, read="duckdb")
    except Exception as exc:
        return False, "", f"Invalid SQL syntax: {exc}"

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        return False, "", "Only a single read-only SELECT statement is allowed."

    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Subquery)):
        return False, "", "Only SELECT queries are permitted."

    for node in tree.walk():
        if isinstance(node, BLOCKED_NODE_TYPES):
            return False, "", f"Blocked SQL operation: {type(node).__name__}."

        if isinstance(node, exp.Anonymous) and node.name.lower() in BLOCKED_FUNCTIONS:
            return False, "", f"Blocked SQL function: {node.name}."

        if isinstance(node, exp.Func):
            func_name = (node.sql_name() or "").lower()
            if func_name in BLOCKED_FUNCTIONS:
                return False, "", f"Blocked SQL function: {func_name}."

    cte_names = {cte.alias_or_name.lower() for cte in tree.find_all(exp.CTE) if cte.alias_or_name}
    if allowed_tables is not None:
        allowed_lower = {t.lower() for t in allowed_tables} | cte_names
        for tbl in tree.find_all(exp.Table):
            tbl_name = (tbl.name or "").lower()
            if tbl.db or tbl.catalog:
                return False, "", "External schema or catalog access is not allowed."
            if tbl_name not in allowed_lower:
                return False, "", f"Unauthorized table reference '{tbl.name}'. Use 'dataset'."

    # Enforce row limit on outer query
    limit_node = tree.args.get("limit")
    if limit_node is None:
        tree.limit(DEFAULT_ROW_LIMIT, copy=False)
    else:
        try:
            current_val = int(limit_node.expression.name)
            if current_val > MAX_ROW_LIMIT or current_val <= 0:
                tree.limit(MAX_ROW_LIMIT, copy=False)
        except Exception:
            tree.limit(DEFAULT_ROW_LIMIT, copy=False)

    return True, tree.sql(dialect="duckdb"), ""
