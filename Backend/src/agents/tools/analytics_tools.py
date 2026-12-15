import json
from pathlib import Path
from langchain_core.tools import tool
from sqlalchemy.orm import Session

from src.services.analytics_service import calculate_statistics, analyze_query_results
from src.services.anomaly_service import run_anomaly_detection
from src.services.database_service import get_authorized_batch
from src.services.file_service import parse_file_to_dataframe


def build_analytics_tools(
    user_id: int,
    dataset_id: int,
    db: Session,
    shared_rows: list[dict] | None = None,
    result_sink: dict | None = None,
) -> list:
    """Factory that builds thin analytics & outlier detection tool wrappers."""

    @tool
    def calculate_statistics_tool(column_name: str = "") -> str:
        """Calculate deterministic KPIs or detailed statistics for a specific column (or all numeric columns if blank)."""
        # Step 1: Compute exact statistics in Python via analytics_service
        stats = calculate_statistics(dataset_id=dataset_id, user_id=user_id, db=db, column_name=column_name)
        if result_sink is not None:
            result_sink["stats"] = stats
        return json.dumps(stats, default=str)

    @tool
    def analyze_query_results_tool(metric_key: str = "") -> str:
        """Detect statistical outliers and summary patterns in the current SQL query results (or full dataset if no SQL rows)."""
        # Step 1: Analyze SQL rows if available; otherwise run dual PyOD + IQR detection on the original dataset
        if shared_rows:
            analysis = analyze_query_results(shared_rows, metric_key=metric_key)
        else:
            batch = get_authorized_batch(db, user_id, dataset_id)
            df = parse_file_to_dataframe(Path(batch.file_path))
            anomalies = run_anomaly_detection(df)
            analysis = {"row_count": len(df), "anomalies": anomalies[:10]}

        # Step 2: Store full analysis in `result_sink` for Investigation evidence persistence
        if result_sink is not None:
            result_sink["anomaly"] = analysis
        return json.dumps(analysis, default=str)

    return [calculate_statistics_tool, analyze_query_results_tool]
