from datetime import datetime, date
from decimal import Decimal
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from src.models.import_batch import ImportBatch
from src.services.file_service import parse_file_to_dataframe


def _clean_json_val(val):
    if pd.isna(val) or val is None:
        return None
    if isinstance(val, (np.integer, int)):
        return int(val)
    if isinstance(val, (np.floating, float)):
        return None if np.isnan(val) or np.isinf(val) else round(float(val), 4)
    if isinstance(val, (datetime, date, pd.Timestamp)):
        return val.isoformat()
    if isinstance(val, Decimal):
        return float(val)
    return str(val)


def profile_dataframe(df: pd.DataFrame) -> dict:
    total_rows = len(df)
    total_cols = len(df.columns)
    dup_count = int(df.duplicated().sum())

    columns_profile = []

    for col in df.columns:
        s = df[col]
        null_count = int(s.isna().sum())
        null_pct = round((null_count / total_rows * 100), 2) if total_rows > 0 else 0.0
        unique_count = int(s.nunique(dropna=True))

        is_num = pd.api.types.is_numeric_dtype(s)
        is_dt = pd.api.types.is_datetime64_any_dtype(s)

        # Detect datetime in string column if applicable
        if not is_num and not is_dt and s.dropna().size > 0:
            sample_non_null = s.dropna().iloc[:20]
            try:
                pd.to_datetime(sample_non_null, errors="raise", format="mixed")
                is_dt = True
            except Exception:
                pass

        col_type = "numeric" if is_num else ("datetime" if is_dt else "string/categorical")

        # Sample values
        sample_vals = [_clean_json_val(v) for v in s.dropna().unique()[:5]]

        stats = None
        if is_num and s.dropna().size > 0:
            clean_s = s.dropna()
            stats = {
                "min": _clean_json_val(clean_s.min()),
                "max": _clean_json_val(clean_s.max()),
                "mean": _clean_json_val(clean_s.mean()),
                "median": _clean_json_val(clean_s.median()),
                "std": _clean_json_val(clean_s.std()),
                "q25": _clean_json_val(clean_s.quantile(0.25)),
                "q75": _clean_json_val(clean_s.quantile(0.75)),
            }

        # Top frequencies
        top_vals = []
        if not is_num and s.dropna().size > 0:
            counts = s.value_counts().head(5)
            top_vals = [{"value": _clean_json_val(k), "count": int(v)} for k, v in counts.items()]

        columns_profile.append({
            "name": str(col),
            "data_type": col_type,
            "pandas_dtype": str(s.dtype),
            "null_count": null_count,
            "null_percentage": null_pct,
            "unique_count": unique_count,
            "is_numeric": is_num,
            "is_datetime": is_dt,
            "sample_values": sample_vals,
            "numeric_stats": stats,
            "top_values": top_vals,
        })

    return {
        "total_rows": total_rows,
        "total_columns": total_cols,
        "duplicate_rows": dup_count,
        "columns": columns_profile,
    }


def get_dataset_profile(dataset_id: int, user_id: int, db: Session) -> dict:
    """Authorized dataset profiling on the original preserved file."""
    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.id == dataset_id, ImportBatch.user_id == user_id)
        .first()
    )
    if not batch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found or access denied.")

    file_path = Path(batch.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset file missing.")

    df = parse_file_to_dataframe(file_path)
    profile = profile_dataframe(df)
    profile["dataset_id"] = batch.id
    profile["file_name"] = batch.file_name
    return profile


def format_compact_profile_for_llm(profile: dict) -> str:
    """Token-efficient profile summary for free-tier LLMs (avoids full JSON dumps)."""
    lines = [
        f"Rows: {profile.get('total_rows', 0)}, Cols: {profile.get('total_columns', 0)}, Dups: {profile.get('duplicate_rows', 0)}"
    ]
    for col in profile.get("columns", []):
        samples = ", ".join(str(v) for v in col.get("sample_values", [])[:3])
        stats_str = ""
        if col.get("numeric_stats"):
            st = col["numeric_stats"]
            stats_str = f" min={st['min']} max={st['max']} mean={st['mean']}"
        lines.append(
            f"- {col['name']} | type={col['data_type']} | nulls={col['null_percentage']}% | uniq={col['unique_count']}{stats_str} | samples=[{samples}]"
        )
    return "\n".join(lines)

