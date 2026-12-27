import json
from pathlib import Path
from langchain_core.tools import tool
from sqlalchemy.orm import Session

from src.services.analytics_service import calculate_statistics, analyze_query_results
from src.services.anomaly_service import run_anomaly_detection
from src.services.database_service import get_authorized_batch
from src.services.file_service import parse_file_to_dataframe


def _extract_matching_rows(df, metric_name: str, observed_value: float | None) -> list[dict]:
    """Return up to 5 dataset rows matching the investigated metric/observed value."""
    if not metric_name or metric_name not in df.columns:
        return []
    series = df[metric_name]
    if observed_value is not None:
        try:
            target = float(observed_value)
            matched = df[(series.astype(float) - target).abs() <= max(0.05, abs(target) * 1e-4)]
        except Exception:
            matched = df.iloc[0:0]
    else:
        matched = df.sort_values(by=metric_name, ascending=False).head(5)

    rows = []
    for idx, row in matched.head(5).iterrows():
        clean_row = {"_row": int(idx) + 1}
        for col in list(df.columns)[:8]:
            val = row[col]
            clean_row[str(col)] = None if val is None or str(val) == "nan" else (round(float(val), 2) if isinstance(val, float) else val)
        rows.append(clean_row)
    return rows


def build_analytics_tools(
    user_id: int,
    dataset_id: int,
    db: Session,
    shared_rows: list[dict] | None = None,
    result_sink: dict | None = None,
    anomaly_context: dict | None = None,
) -> list:
    """Factory that builds thin analytics & outlier detection tool wrappers."""

    @tool
    def calculate_statistics_tool(column_name: str = "") -> str:
        """Calculate deterministic KPIs or detailed statistics for a specific column (or all numeric columns if blank)."""
        target_col = column_name or (anomaly_context.get("metric_name", "") if anomaly_context else "")
        # Step 1: Compute exact statistics in Python via analytics_service
        stats = calculate_statistics(dataset_id=dataset_id, user_id=user_id, db=db, column_name=target_col)
        if result_sink is not None:
            result_sink["stats"] = stats
        return json.dumps(stats, default=str)

    @tool
    def analyze_query_results_tool(metric_key: str = "") -> str:
        """Detect statistical outliers and summary patterns in the current SQL query results (or full dataset if no SQL rows)."""
        # Step 1: Analyze SQL rows if available; otherwise inspect the dataset (focused on anomaly_context if provided)
        if shared_rows:
            analysis = analyze_query_results(shared_rows, metric_key=metric_key)
        else:
            batch = get_authorized_batch(db, user_id, dataset_id)
            df = parse_file_to_dataframe(Path(batch.file_path))
            anomalies = run_anomaly_detection(df)
            if anomaly_context and anomaly_context.get("metric_name"):
                target_metric = anomaly_context["metric_name"]
                anomalies = [a for a in anomalies if a.get("metric_name") == target_metric]
                matching_rows = _extract_matching_rows(df, target_metric, anomaly_context.get("observed_value"))
                analysis = {
                    "row_count": len(df),
                    "target_metric": target_metric,
                    "matching_rows": matching_rows,
                    "anomalies": anomalies[:5],
                }
            else:
                analysis = {"row_count": len(df), "anomalies": anomalies[:8]}

        # Step 2: Store full analysis in `result_sink` for Investigation evidence persistence
        if result_sink is not None:
            result_sink["anomaly"] = analysis
        return json.dumps(analysis, default=str)

    return [calculate_statistics_tool, analyze_query_results_tool]
