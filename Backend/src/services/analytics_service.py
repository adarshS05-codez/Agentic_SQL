from typing import Any
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.models.import_batch import ImportBatch
from src.services.file_service import parse_file_to_dataframe


def _clean_val(val):
    if pd.isna(val) or val is None:
        return None
    if isinstance(val, (np.integer, int)):
        return int(val)
    if isinstance(val, (np.floating, float)):
        return None if np.isnan(val) or np.isinf(val) else round(float(val), 2)
    return str(val)


def get_dataset_kpis(df: pd.DataFrame, column_roles: list[dict] | None = None) -> dict[str, Any]:
    total_records = len(df)
    if total_records == 0:
        return {"total_records": 0, "metrics": []}

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    # Filter out obvious ID columns
    metric_cols = [c for c in numeric_cols if not c.lower().endswith("_id") and not c.lower() == "id"]

    # Also detect candidate key metrics
    kpis = []
    for col in metric_cols[:6]:  # top 6 numeric metrics
        series = df[col].dropna()
        if len(series) > 0:
            kpis.append({
                "metric_name": col,
                "label": col.replace("_", " ").title(),
                "total": _clean_val(series.sum()),
                "average": _clean_val(series.mean()),
                "min": _clean_val(series.min()),
                "max": _clean_val(series.max()),
            })

    # Find categorical dimensions with good cardinality
    dimension_cols = [
        c for c in df.select_dtypes(include=["object"]).columns
        if 2 <= df[c].nunique() <= 30
    ]

    # Find date columns
    date_cols = [
        c for c in df.columns
        if pd.api.types.is_datetime64_any_dtype(df[c]) or "date" in c.lower()
    ]

    return {
        "total_records": total_records,
        "kpi_metrics": kpis,
        "available_dimensions": dimension_cols,
        "available_dates": date_cols,
    }


def compute_group_aggregation(
    df: pd.DataFrame,
    group_by: str,
    metric: str,
    agg: str = "sum",
    limit: int = 10,
) -> list[dict[str, Any]]:
    if group_by not in df.columns:
        return []

    if metric == "__count__":
        grouped = (
            df.groupby(group_by, dropna=True)
            .size()
            .reset_index(name="value")
        )
        grouped.columns = ["label", "value"]
    else:
        if metric not in df.columns:
            return []
        agg_map = {"sum": "sum", "avg": "mean", "mean": "mean", "count": "count", "min": "min", "max": "max"}
        agg_func = agg_map.get((agg or "sum").lower(), "sum")
        grouped = (
            df.groupby(group_by, dropna=True)[metric]
            .agg(agg_func)
            .reset_index()
        )
        grouped.columns = ["label", "value"]

    grouped = grouped.sort_values(by="value", ascending=False)
    if limit and limit > 0:
        grouped = grouped.head(limit)

    return [
        {"label": _clean_val(row["label"]), "value": _clean_val(row["value"])}
        for _, row in grouped.iterrows()
    ]


def build_custom_chart_payload(
    df: pd.DataFrame,
    x_col: str | None = None,
    y_col: str | None = None,
    agg: str = "sum",
    limit: int = 10,
) -> dict[str, Any]:
    """Build Power BI-style customizable chart payload from any dataset columns."""
    all_cols = [str(c) for c in df.columns]
    numeric_cols = [str(c) for c in df.select_dtypes(include=[np.number]).columns if not str(c).lower().endswith("_id") and str(c).lower() != "id"]
    dimension_cols = [
        str(c) for c in df.columns
        if str(c) not in numeric_cols and 2 <= df[c].nunique(dropna=True) <= 100
    ]

    chosen_x = x_col if x_col in all_cols else (dimension_cols[0] if dimension_cols else (all_cols[0] if all_cols else None))
    chosen_y = y_col if (y_col == "__count__" or y_col in numeric_cols) else (numeric_cols[0] if numeric_cols else "__count__")
    chosen_agg = (agg or "sum").lower()
    if chosen_y == "__count__":
        chosen_agg = "count"

    rows = (
        compute_group_aggregation(df, group_by=chosen_x, metric=chosen_y, agg=chosen_agg, limit=limit)
        if chosen_x and chosen_y else []
    )

    return {
        "x_col": chosen_x,
        "y_col": chosen_y,
        "agg": chosen_agg,
        "limit": limit,
        "all_columns": all_cols,
        "dimension_columns": dimension_cols,
        "numeric_columns": numeric_cols,
        "data": rows,
    }


def compute_time_trend(
    df: pd.DataFrame,
    date_col: str | None = None,
    metric_col: str | None = None,
    period: str = "monthly",
) -> list[dict[str, Any]]:
    # Automatically locate date and metric if not specified
    if not date_col:
        for c in df.columns:
            c_lower = c.lower()
            if pd.api.types.is_datetime64_any_dtype(df[c]) or any(k in c_lower for k in ("date", "time", "timestamp")):
                date_col = c
                break

    if not metric_col:
        num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        metric_cols = [c for c in num_cols if not c.lower().endswith("_id") and c.lower() != "id"]
        # Prefer total/revenue/amount/salary/energy metrics if present
        preferred = next(
            (c for c in metric_cols if any(k in c.lower() for k in ("total", "revenue", "amount", "sales", "salary", "kwh", "cost", "price"))),
            None,
        )
        metric_col = preferred or (metric_cols[0] if metric_cols else None)

    if not date_col or not metric_col or date_col not in df.columns or metric_col not in df.columns:
        return []

    df_copy = df.copy()
    try:
        df_copy[date_col] = pd.to_datetime(df_copy[date_col], errors="coerce")
        df_copy = df_copy.dropna(subset=[date_col])
        if len(df_copy) == 0:
            return []

        p_norm = (period or "monthly").lower().strip()
        if p_norm == "daily":
            df_copy["_sort_key"] = df_copy[date_col].dt.strftime("%Y-%m-%d")
            df_copy["period"] = df_copy[date_col].dt.strftime("%d %b")
        elif p_norm == "weekly":
            wk = df_copy[date_col].dt.to_period("W")
            df_copy["_sort_key"] = wk.astype(str)
            df_copy["period"] = wk.apply(lambda p: p.start_time.strftime("%d %b"))
        else:
            mo = df_copy[date_col].dt.to_period("M")
            df_copy["_sort_key"] = mo.astype(str)
            df_copy["period"] = mo.astype(str)

        trend = (
            df_copy.groupby(["_sort_key", "period"])[metric_col]
            .agg(total="sum", average="mean", count="count")
            .reset_index()
            .sort_values(by="_sort_key")
        )

        return [
            {
                "period": str(row["period"]),
                "value": _clean_val(row["total"]),
                "average": _clean_val(row["average"]),
                "count": int(row["count"]),
                "metric_name": metric_col,
                "date_column": date_col,
            }
            for _, row in trend.iterrows()
        ]
    except Exception:
        return []


def calculate_statistics(dataset_id: int, user_id: int, db: Session, column_name: str = "") -> dict[str, Any]:
    """Authorized deterministic statistics & KPIs on original preserved dataset."""
    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.id == dataset_id, ImportBatch.user_id == user_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found or access denied.")

    df = parse_file_to_dataframe(Path(batch.file_path))
    if column_name and column_name in df.columns:
        s = df[column_name].dropna()
        if pd.api.types.is_numeric_dtype(s) and len(s) > 0:
            return {
                "column": column_name,
                "count": int(len(s)),
                "sum": _clean_val(s.sum()),
                "mean": _clean_val(s.mean()),
                "median": _clean_val(s.median()),
                "min": _clean_val(s.min()),
                "max": _clean_val(s.max()),
                "std": _clean_val(s.std()),
            }
        return {
            "column": column_name,
            "count": int(len(s)),
            "unique_count": int(s.nunique()),
            "top_values": [{"value": _clean_val(k), "count": int(v)} for k, v in s.value_counts().head(5).items()],
        }
    return get_dataset_kpis(df)


def analyze_query_results(rows: list[dict[str, Any]], metric_key: str = "") -> dict[str, Any]:
    """Deterministic anomaly/pattern check on SQL query result rows."""
    if not rows:
        return {"row_count": 0, "anomalies": [], "summary": {}}

    df = pd.DataFrame(rows)
    if metric_key and metric_key in df.columns:
        num_cols = [metric_key] if pd.api.types.is_numeric_dtype(df[metric_key]) else []
    else:
        num_cols = [
            c for c in df.select_dtypes(include=[np.number]).columns
            if not c.lower().endswith("_id") and c.lower() != "id"
        ]

    outliers = []
    summary = {}
    for col in num_cols[:4]:
        s = df[col].dropna()
        if len(s) < 3:
            continue
        mean_v, std_v = float(s.mean()), float(s.std() or 0)
        med_v = float(s.median())
        q25, q75 = float(s.quantile(0.25)), float(s.quantile(0.75))
        iqr = q75 - q25
        summary[col] = {"mean": round(mean_v, 2), "median": round(med_v, 2), "min": round(float(s.min()), 2), "max": round(float(s.max()), 2)}

        if iqr > 0:
            lo, hi = q25 - 1.5 * iqr, q75 + 1.5 * iqr
            flagged = df[(df[col] < lo) | (df[col] > hi)]
        elif std_v > 0:
            flagged = df[((df[col] - mean_v).abs() / std_v) > 2.0]
        else:
            flagged = df.iloc[0:0]

        for idx, row in flagged.head(5).iterrows():
            val = float(row[col])
            dev = ((val - med_v) / med_v * 100) if med_v != 0 else 100.0
            outliers.append({
                "row_index": int(idx),
                "metric_name": col,
                "observed_value": round(val, 2),
                "expected_value": round(med_v, 2),
                "deviation_percentage": round(dev, 2),
                "severity": "High" if abs(dev) > 80 else "Medium",
            })

    return {"row_count": len(df), "summary": summary, "anomalies": outliers}

