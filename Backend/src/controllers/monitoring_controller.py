from pathlib import Path
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from src.models.user import User
from src.models.import_batch import ImportBatch
from src.models.anomaly import Anomaly
from src.services.file_service import parse_file_to_dataframe
from src.services import analytics_service, anomaly_service


def _get_latest_user_dataframe(current_user: User, db: Session):
    batch = (
        db.query(ImportBatch)
        .filter(ImportBatch.user_id == current_user.id, ImportBatch.status == "completed")
        .order_by(ImportBatch.uploaded_at.desc())
        .first()
    )
    if not batch:
        return None, None

    target_path = Path(batch.file_path)
    if not target_path.exists():
        return None, None

    df = parse_file_to_dataframe(target_path)
    return df, batch


def get_business_overview(current_user: User, db: Session) -> dict:
    df, batch = _get_latest_user_dataframe(current_user, db)
    if df is None:
        return {
            "total_revenue": 0,
            "total_orders": 0,
            "average_order_value": 0,
            "cancellation_rate": 0,
            "payment_failure_rate": 0,
        }

    kpis = analytics_service.get_dataset_kpis(df)

    # If e-commerce dataset with specific standard columns:
    cols = [c.lower() for c in df.columns]
    rev_col = next((c for c in df.columns if c.lower() in ["line_total", "revenue", "sales", "total_price", "amount"]), None)
    ord_id_col = next((c for c in df.columns if c.lower() in ["order_id", "order_number", "id"]), None)
    status_col = next((c for c in df.columns if "status" in c.lower() and "pay" not in c.lower()), None)
    pay_status_col = next((c for c in df.columns if "pay" in c.lower() and "status" in c.lower()), None)

    total_rev = float(df[rev_col].sum()) if rev_col else 0.0
    total_ords = int(df[ord_id_col].nunique()) if ord_id_col else len(df)
    aov = round(total_rev / total_ords, 2) if total_ords > 0 else 0.0

    cancel_rate = 0.0
    if status_col:
        canceled_count = int(df[status_col].astype(str).str.contains("cancel|return", case=False, na=False).sum())
        cancel_rate = round((canceled_count / total_ords * 100), 2) if total_ords > 0 else 0.0

    fail_rate = 0.0
    if pay_status_col:
        failed_count = int(df[pay_status_col].astype(str).str.contains("fail|decline", case=False, na=False).sum())
        fail_rate = round((failed_count / total_ords * 100), 2) if total_ords > 0 else 0.0

    return {
        "total_revenue": total_rev,
        "total_orders": total_ords,
        "average_order_value": aov,
        "cancellation_rate": cancel_rate,
        "payment_failure_rate": fail_rate,
        "kpi_metrics": kpis.get("kpi_metrics", []),
    }


def get_sales_trends(
    current_user: User,
    db: Session,
    period: str = "daily",
    metric_col: str | None = None,
) -> dict:
    df, _ = _get_latest_user_dataframe(current_user, db)
    if df is None:
        return {
            "trends": [],
            "metric_name": None,
            "date_column": None,
            "available_metrics": [],
            "segment_breakdown": [],
            "segment_column": None,
        }

    kpis = analytics_service.get_dataset_kpis(df)
    available_metrics = [m["metric_name"] for m in kpis.get("kpi_metrics", [])]
    active_metric = metric_col if metric_col in available_metrics else (available_metrics[0] if available_metrics else None)

    trends = analytics_service.compute_time_trend(df, metric_col=active_metric, period=period)
    formatted_trends = [
        {
            "period": t["period"],
            "revenue": t["value"] or 0,
            "average": t.get("average") or 0,
            "orders": t["count"],
        }
        for t in trends
    ]

    dims = kpis.get("available_dimensions", [])
    seg_col = dims[0] if dims else None
    seg_breakdown = (
        analytics_service.compute_group_aggregation(df, group_by=seg_col, metric=active_metric, agg="sum", limit=8)
        if seg_col and active_metric else []
    )

    return {
        "trends": formatted_trends,
        "metric_name": trends[0]["metric_name"] if trends else active_metric,
        "date_column": trends[0]["date_column"] if trends else None,
        "available_metrics": available_metrics,
        "segment_column": seg_col,
        "segment_breakdown": seg_breakdown,
    }


def run_anomaly_detection_controller(current_user: User, db: Session) -> list[dict]:
    df, batch = _get_latest_user_dataframe(current_user, db)
    if df is None or batch is None:
        return []

    raw_anomalies = anomaly_service.run_anomaly_detection(df)
    saved_records = []

    # Store in database
    for anom in raw_anomalies:
        rec = Anomaly(
            user_id=current_user.id,
            import_batch_id=batch.id,
            metric_name=anom["metric_name"],
            observed_value=anom["observed_value"],
            expected_value=anom["expected_value"],
            deviation_percentage=anom["deviation_percentage"],
            severity=anom["severity"],
            description=anom["description"],
            status="open",
        )
        db.add(rec)
        db.flush()
        saved_records.append({
            "id": rec.id,
            "metric_name": rec.metric_name,
            "observed_value": float(rec.observed_value),
            "expected_value": float(rec.expected_value),
            "deviation_percentage": float(rec.deviation_percentage),
            "severity": rec.severity,
            "description": rec.description,
            "status": rec.status,
        })

    db.commit()
    return saved_records


def get_monitoring_results(current_user: User, db: Session) -> list[dict]:
    records = (
        db.query(Anomaly)
        .filter(Anomaly.user_id == current_user.id)
        .order_by(Anomaly.detected_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "metric_name": r.metric_name,
            "observed_value": float(r.observed_value),
            "expected_value": float(r.expected_value),
            "deviation_percentage": float(r.deviation_percentage),
            "severity": r.severity,
            "description": r.description,
            "status": r.status,
        }
        for r in records
    ]

