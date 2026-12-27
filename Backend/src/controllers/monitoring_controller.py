from pathlib import Path
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from src.models.user import User
from src.models.import_batch import ImportBatch
from src.models.anomaly import Anomaly
from src.services.file_service import parse_file_to_dataframe
from src.services import analytics_service, anomaly_service


def _get_target_user_dataframe(current_user: User, db: Session, batch_id: int | None = None):
    query = db.query(ImportBatch).filter(
        ImportBatch.user_id == current_user.id,
        ImportBatch.status == "completed",
    )
    if batch_id is not None:
        batch = query.filter(ImportBatch.id == batch_id).first()
    else:
        batch = query.order_by(ImportBatch.uploaded_at.desc()).first()

    if not batch:
        return None, None

    target_path = Path(batch.file_path)
    if not target_path.exists():
        return None, batch

    df = parse_file_to_dataframe(target_path)
    return df, batch


def _get_latest_user_dataframe(current_user: User, db: Session):
    return _get_target_user_dataframe(current_user, db, batch_id=None)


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


def _is_legacy_or_statistical(rec: Anomaly, meta: dict) -> bool:
    if meta.get("legacy") or meta.get("finding_category") == "statistical_observation":
        return True
    desc = (rec.description or "").lower()
    return "deviates from expected median" in desc or "pyod" in desc or "iqr" in desc or meta.get("issue_type") == "Unusual Pattern"


def _build_anomaly_response(rec: Anomaly, batch: ImportBatch, df, col_map: dict | None) -> dict:
    meta = anomaly_service.parse_anomaly_metadata(rec.description)
    row_index = meta.get("row_index")
    record_summary = {}
    record_data = {}

    if df is not None and col_map is not None:
        target_idx = row_index if isinstance(row_index, int) and 1 <= row_index <= len(df) else None
        if target_idx is not None:
            details = anomaly_service.extract_row_details(df.iloc[target_idx - 1], target_idx, col_map)
            record_summary = details["summary"]
            record_data = details["raw_fields"]

    record_key = meta.get("record_key") or record_summary.get("record_id") or (f"Row #{row_index}" if row_index else rec.metric_name)
    sev_map = {"High": "Critical", "Medium": "Warning", "Low": "Info"}
    severity = sev_map.get(rec.severity, rec.severity)
    calc = meta.get("calculation_breakdown")
    issues = meta.get("issues") or []
    primary_issue = issues[0] if issues else {}

    expected_val = primary_issue.get("expected_value")
    if expected_val is None and calc and primary_issue.get("issue_type") == "Order Total Mismatch":
        expected_val = calc.get("calculated_total")

    actual_val = primary_issue.get("actual_value")
    if actual_val is None:
        actual_val = float(rec.observed_value)

    diff_val = primary_issue.get("difference")
    if diff_val is None and calc and primary_issue.get("issue_type") == "Order Total Mismatch":
        diff_val = calc.get("difference")

    return {
        "id": rec.id,
        "dataset_id": batch.id,
        "dataset_name": batch.file_name,
        "total_rows": len(df) if df is not None else batch.total_rows,
        "row_index": row_index,
        "record_key": record_key,
        "metric_name": rec.metric_name,
        "observed_value": actual_val,
        "expected_value": expected_val,
        "difference": diff_val,
        "severity": severity,
        "issue_type": meta.get("issue_type") or "Business Rule Violation",
        "issue_title": meta.get("issue_title") or "Validation Issue",
        "description": meta.get("summary") or rec.description,
        "issues": issues,
        "calculation_breakdown": calc,
        "record_summary": record_summary,
        "record_data": record_data,
        "status": rec.status,
        "detected_at": rec.detected_at.isoformat() if rec.detected_at else None,
    }


def run_anomaly_detection_controller(current_user: User, db: Session, batch_id: int | None = None) -> list[dict]:
    df, batch = _get_target_user_dataframe(current_user, db, batch_id=batch_id)
    if df is None or batch is None:
        return []

    # Clear previous un-investigated anomalies for this batch so re-runs don't duplicate rows
    db.query(Anomaly).filter(
        Anomaly.user_id == current_user.id,
        Anomaly.import_batch_id == batch.id,
        Anomaly.status == "open",
    ).delete(synchronize_session=False)

    existing_investigated_keys = set()
    for a in db.query(Anomaly).filter(
        Anomaly.user_id == current_user.id,
        Anomaly.import_batch_id == batch.id,
        Anomaly.status != "open",
    ).all():
        meta = anomaly_service.parse_anomaly_metadata(a.description)
        if not _is_legacy_or_statistical(a, meta):
            existing_investigated_keys.add((meta.get("row_index"), meta.get("record_key"), meta.get("issue_type")))

    raw_anomalies = anomaly_service.run_anomaly_detection(df)
    saved_orm: list[Anomaly] = []

    for anom in raw_anomalies:
        key = (anom.get("row_index"), anom.get("record_key"), anom.get("issue_type"))
        if key in existing_investigated_keys:
            continue
        rec = Anomaly(
            user_id=current_user.id,
            import_batch_id=batch.id,
            metric_name=anom["metric_name"],
            observed_value=anom["observed_value"],
            expected_value=anom["expected_value"],
            deviation_percentage=0.0,
            severity=anom["severity"],
            description=anomaly_service.serialize_anomaly_metadata(anom),
            status="open",
        )
        db.add(rec)
        db.flush()
        saved_orm.append(rec)

    db.commit()
    col_map = anomaly_service.detect_column_mapping([str(c) for c in df.columns])
    return [_build_anomaly_response(r, batch, df, col_map) for r in saved_orm]


def get_monitoring_results(current_user: User, db: Session, batch_id: int | None = None) -> list[dict]:
    df, batch = _get_target_user_dataframe(current_user, db, batch_id=batch_id)
    if batch is None:
        return []

    records = (
        db.query(Anomaly)
        .filter(Anomaly.user_id == current_user.id, Anomaly.import_batch_id == batch.id)
        .order_by(Anomaly.detected_at.desc(), Anomaly.id.asc())
        .all()
    )
    col_map = anomaly_service.detect_column_mapping([str(c) for c in df.columns]) if df is not None else None
    results = []
    for r in records:
        meta = anomaly_service.parse_anomaly_metadata(r.description)
        if _is_legacy_or_statistical(r, meta):
            continue
        results.append(_build_anomaly_response(r, batch, df, col_map))
    return results

