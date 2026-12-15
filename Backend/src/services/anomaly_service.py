from decimal import Decimal
from typing import Any
import numpy as np
import pandas as pd


def detect_anomalies_statistical(df: pd.DataFrame) -> list[dict[str, Any]]:
    anomalies = []
    numeric_cols = df.select_dtypes(include=[np.number]).columns

    for col in numeric_cols:
        if col.lower().endswith("id") or col.lower() == "id":
            continue

        s = df[col].dropna()
        if len(s) < 8:
            continue

        q25 = s.quantile(0.25)
        q75 = s.quantile(0.75)
        iqr = q75 - q25

        if iqr == 0:
            continue

        lower_bound = q25 - (1.5 * iqr)
        upper_bound = q75 + (1.5 * iqr)
        median_val = s.median()

        outliers = s[(s < lower_bound) | (s > upper_bound)]

        for idx, val in outliers.head(5).items():
            diff = val - median_val
            dev_pct = (diff / median_val * 100) if median_val != 0 else 100.0

            abs_dev = abs(dev_pct)
            severity = "High" if abs_dev > 100 else ("Medium" if abs_dev > 50 else "Low")

            anomalies.append({
                "metric_name": col,
                "observed_value": round(float(val), 2),
                "expected_value": round(float(median_val), 2),
                "deviation_percentage": round(float(dev_pct), 2),
                "severity": severity,
                "description": f"Value {val:.1f} in '{col}' significantly deviates from expected median ({median_val:.1f}).",
                "method": "IQR Outlier Detection"
            })

    return anomalies


def detect_anomalies_pyod(df: pd.DataFrame) -> list[dict[str, Any]]:
    try:
        from pyod.models.ecod import ECOD

        numeric_df = df.select_dtypes(include=[np.number]).copy()
        # Drop ID-like columns
        drop_cols = [c for c in numeric_df.columns if c.lower().endswith("id") or c.lower() == "id"]
        numeric_df = numeric_df.drop(columns=drop_cols)

        # Drop rows with NaNs or fill with median
        numeric_df = numeric_df.fillna(numeric_df.median())

        if len(numeric_df) < 15 or len(numeric_df.columns) == 0:
            return []

        clf = ECOD(contamination=0.05)
        clf.fit(numeric_df)
        labels = clf.labels_  # 0: inliers, 1: outliers

        outlier_indices = np.where(labels == 1)[0]
        results = []

        for idx in outlier_indices[:5]:
            row = numeric_df.iloc[idx]
            # Find the most extreme column for this row
            z_scores = ((row - numeric_df.mean()) / (numeric_df.std() + 1e-9)).abs()
            top_col = z_scores.idxmax()

            obs = float(row[top_col])
            exp = float(numeric_df[top_col].median())
            dev = ((obs - exp) / exp * 100) if exp != 0 else 100.0

            results.append({
                "metric_name": top_col,
                "observed_value": round(obs, 2),
                "expected_value": round(exp, 2),
                "deviation_percentage": round(dev, 2),
                "severity": "High" if abs(dev) > 80 else "Medium",
                "description": f"Multivariate tabular anomaly detected by PyOD (ECOD) with extreme feature '{top_col}'.",
                "method": "PyOD (ECOD)"
            })

        return results

    except Exception:
        return []


def run_anomaly_detection(df: pd.DataFrame) -> list[dict[str, Any]]:
    # 1. Run PyOD detector
    pyod_anomalies = detect_anomalies_pyod(df)

    # 2. Run statistical IQR detector
    stat_anomalies = detect_anomalies_statistical(df)

    # Combine & deduplicate by (metric_name, observed_value)
    combined = []
    seen = set()

    for item in pyod_anomalies + stat_anomalies:
        key = (item["metric_name"], item["observed_value"])
        if key not in seen:
            seen.add(key)
            combined.append(item)

    return combined

