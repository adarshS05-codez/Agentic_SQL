from typing import Any

MAX_CHART_POINTS = 30
ALLOWED_CHART_TYPES = {"bar", "line", "pie"}


def create_chart_data(
    rows: list[dict[str, Any]],
    chart_type: str = "bar",
    x_key: str = "",
    y_key: str = "",
    title: str = "Chart",
) -> dict[str, Any]:
    """Convert tabular query results into a compact Recharts-ready payload."""
    if not rows:
        return {"ok": False, "error": "No rows available for chart generation."}

    ctype = chart_type.lower().strip()
    if ctype not in ALLOWED_CHART_TYPES:
        ctype = "bar"

    sample = rows[0]
    keys = list(sample.keys())
    if not x_key or x_key not in sample:
        x_key = keys[0]
    if not y_key or y_key not in sample:
        numeric_keys = [k for k in keys if isinstance(sample.get(k), (int, float)) and k != x_key]
        y_key = numeric_keys[0] if numeric_keys else (keys[1] if len(keys) > 1 else keys[0])

    trimmed = rows[:MAX_CHART_POINTS]
    data = [{x_key: r.get(x_key), y_key: r.get(y_key)} for r in trimmed]

    return {
        "ok": True,
        "chart_type": ctype,
        "title": title,
        "x_key": x_key,
        "y_key": y_key,
        "data": data,
        "points_count": len(data),
    }
