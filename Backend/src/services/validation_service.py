from typing import Any
import numpy as np
import pandas as pd


def validate_dataset_quality(df: pd.DataFrame) -> dict[str, Any]:
    total_rows = len(df)
    issues = []
    penalty = 0

    if total_rows == 0:
        return {
            "is_valid": False,
            "quality_score": 0.0,
            "issues": [{"severity": "error", "message": "Dataset contains 0 rows."}]
        }

    # 1. Missing value checks
    for col in df.columns:
        null_count = int(df[col].isna().sum())
        null_pct = (null_count / total_rows) * 100

        if null_pct > 50:
            issues.append({
                "column": col,
                "severity": "critical",
                "message": f"Column '{col}' has {null_pct:.1f}% missing values."
            })
            penalty += 15
        elif null_pct > 20:
            issues.append({
                "column": col,
                "severity": "warning",
                "message": f"Column '{col}' has {null_pct:.1f}% missing values."
            })
            penalty += 5

    # 2. Duplicate rows check
    dup_count = int(df.duplicated().sum())
    if dup_count > 0:
        issues.append({
            "column": None,
            "severity": "warning",
            "message": f"Dataset contains {dup_count} duplicate row(s)."
        })
        penalty += min(dup_count * 2, 10)

    # 3. Numeric range checks (negative values on columns that typically shouldn't be negative)
    non_negative_keywords = ["price", "cost", "salary", "age", "count", "quantity", "qty", "inventory", "revenue"]
    for col in df.select_dtypes(include=[np.number]).columns:
        col_lower = col.lower()
        if any(kw in col_lower for kw in non_negative_keywords):
            neg_count = int((df[col] < 0).sum())
            if neg_count > 0:
                issues.append({
                    "column": col,
                    "severity": "warning",
                    "message": f"Column '{col}' has {neg_count} negative value(s)."
                })
                penalty += 5

    quality_score = max(0, min(100, 100 - penalty))

    return {
        "is_valid": penalty < 50,
        "quality_score": quality_score,
        "issues_count": len(issues),
        "issues": issues,
    }
