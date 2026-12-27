import json
from typing import Any
import numpy as np
import pandas as pd

from src.config.settings import get_settings


def _find_col(columns: list[str], candidates: list[str], contains_all: list[str] | None = None) -> str | None:
    """Find first matching column name case-insensitively without hardcoding exact names."""
    col_map = {str(c).lower().strip(): str(c) for c in columns}
    for cand in candidates:
        if cand in col_map:
            return col_map[cand]
    if contains_all:
        for col_low, orig in col_map.items():
            if all(tok in col_low for tok in contains_all):
                return orig
    return None


def _safe_float(val: Any) -> float | None:
    if val is None or pd.isna(val):
        return None
    try:
        num = float(val)
        return None if (np.isnan(num) or np.isinf(num)) else round(num, 2)
    except Exception:
        return None


def _clean_cell(val: Any) -> Any:
    if val is None or pd.isna(val):
        return None
    if isinstance(val, (np.integer, int)):
        return int(val)
    if isinstance(val, (np.floating, float)):
        return None if (np.isnan(val) or np.isinf(val)) else round(float(val), 2)
    return str(val)


def detect_column_mapping(columns: list[str]) -> dict[str, str | None]:
    """Dynamically map available dataset columns to common business concepts (only if present)."""
    return {
        "record_id": _find_col(columns, ["order_id", "order_no", "invoice_id", "transaction_id", "txn_id", "id"]),
        "date": _find_col(columns, ["order_date", "date", "created_at", "transaction_date", "invoice_date"]),
        "ship_date": _find_col(columns, ["ship_date", "shipped_date", "dispatch_date"]),
        "delivery_date": _find_col(columns, ["delivery_date", "delivered_date"]),
        "customer_id": _find_col(columns, ["customer_id", "cust_id", "client_id", "user_id"]),
        "customer_name": _find_col(columns, ["customer_name", "cust_name", "client_name", "customer"]),
        "product_id": _find_col(columns, ["product_id", "sku", "item_id"]),
        "product": _find_col(columns, ["product_name", "item_name", "product", "item", "sku"]),
        "category": _find_col(columns, ["category", "product_category", "department", "segment"]),
        "quantity": _find_col(columns, ["quantity", "qty", "units", "count"]),
        "unit_price": _find_col(columns, ["unit_price", "price", "rate", "item_price"]),
        "discount_percent": _find_col(columns, ["discount_percent", "discount_pct", "disc_pct"]),
        "discount_amount": _find_col(columns, ["discount_amount", "discount", "disc_amt"]),
        "tax_amount": _find_col(columns, ["tax_amount", "tax", "gst", "vat"]),
        "shipping_fee": _find_col(columns, ["shipping_fee", "shipping", "delivery_fee", "freight"]),
        "total_amount": _find_col(columns, ["total_amount", "order_total", "grand_total", "total", "amount", "revenue", "sales"]),
        "status": _find_col(columns, ["order_status", "status"]),
    }


def extract_row_details(row: pd.Series, row_index: int, col_map: dict[str, str | None]) -> dict[str, Any]:
    """Extract only fields that actually exist in the uploaded dataset for a single row."""
    raw_fields: dict[str, Any] = {}
    for col in row.index:
        raw_fields[str(col)] = _clean_cell(row[col])

    summary: dict[str, Any] = {"row_number": row_index}
    for key, col_name in col_map.items():
        if col_name and col_name in row.index:
            summary[key] = _clean_cell(row[col_name])
    return {"summary": summary, "raw_fields": raw_fields}


def _severity_rank(sev: str) -> int:
    return {"Critical": 3, "Warning": 2, "Info": 1}.get(sev, 1)


def _compute_row_calculation(row: pd.Series, col_map: dict[str, str | None]) -> dict[str, Any] | None:
    """Compute record-specific expected total from that row's own values."""
    qty_col = col_map["quantity"]
    price_col = col_map["unit_price"]
    total_col = col_map["total_amount"]
    if not (qty_col and price_col and total_col):
        return None

    qty = _safe_float(row.get(qty_col))
    unit_price = _safe_float(row.get(price_col))
    recorded_total = _safe_float(row.get(total_col))
    if qty is None or unit_price is None or recorded_total is None:
        return None

    subtotal = round(qty * unit_price, 2)
    disc_amt = _safe_float(row.get(col_map["discount_amount"])) if col_map["discount_amount"] else None
    disc_pct = _safe_float(row.get(col_map["discount_percent"])) if col_map["discount_percent"] else None
    if disc_amt is None and disc_pct is not None:
        disc_amt = round(subtotal * (disc_pct / 100.0), 2)
    disc_used = disc_amt or 0.0

    tax_amt = (_safe_float(row.get(col_map["tax_amount"])) or 0.0) if col_map["tax_amount"] else 0.0
    ship_fee = (_safe_float(row.get(col_map["shipping_fee"])) or 0.0) if col_map["shipping_fee"] else 0.0

    calculated_total = round(subtotal - disc_used + tax_amt + ship_fee, 2)
    difference = round(recorded_total - calculated_total, 2)

    return {
        "quantity": qty,
        "unit_price": unit_price,
        "subtotal": subtotal,
        "discount": disc_used,
        "tax": tax_amt,
        "shipping_fee": ship_fee,
        "calculated_total": calculated_total,
        "recorded_total": recorded_total,
        "difference": difference,
        "has_discount_col": bool(col_map["discount_amount"] or col_map["discount_percent"]),
        "has_tax_col": bool(col_map["tax_amount"]),
        "has_shipping_col": bool(col_map["shipping_fee"]),
    }


def _verify_calculation_formula(df: pd.DataFrame, col_map: dict[str, str | None]) -> bool:
    """Verify that the total formula holds for the majority of valid rows before flagging mismatches."""
    if not (col_map["quantity"] and col_map["unit_price"] and col_map["total_amount"]):
        return False

    checked = 0
    matched = 0
    for _, row in df.iterrows():
        calc = _compute_row_calculation(row, col_map)
        if calc is None or calc["quantity"] <= 0:
            continue
        checked += 1
        if abs(calc["difference"]) <= 0.5:
            matched += 1

    return checked > 0 and (matched / checked) >= 0.5


def _parse_valid_date(val: Any) -> pd.Timestamp | None:
    if val is None or pd.isna(val) or str(val).strip() == "":
        return None
    try:
        ts = pd.to_datetime(val, errors="coerce")
        return None if pd.isna(ts) else ts
    except Exception:
        return None


def run_anomaly_detection(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Detect only genuine business-rule and data-validation issues, grouped once per affected record."""
    if df is None or df.empty:
        return []

    settings = get_settings()
    max_discount_pct = getattr(settings, "MAX_DISCOUNT_PERCENT", None)
    columns = [str(c) for c in df.columns]
    col_map = detect_column_mapping(columns)
    id_col = col_map["record_id"]
    prod_col = col_map["product_id"] or col_map["product"]
    formula_verified = _verify_calculation_formula(df, col_map)

    violations_by_row: dict[int, list[dict[str, Any]]] = {}
    calc_by_row: dict[int, dict[str, Any]] = {}

    def add_violation(row_idx: int, issue: dict[str, Any]):
        violations_by_row.setdefault(row_idx, []).append(issue)

    # D. Duplicate Records check (do not flag multi-item orders with different products)
    dup_row_indices: set[int] = set()
    if id_col:
        if prod_col and prod_col in df.columns:
            # Duplicate only if both record_id and product repeat
            key_df = df[[id_col, prod_col]].dropna(subset=[id_col]).astype(str).apply(lambda s: s.str.strip())
            dup_mask = key_df.duplicated(keep=False)
            dup_row_indices.update(int(i) + 1 for i in key_df.index[dup_mask])
        else:
            id_series = df[id_col].dropna().astype(str).str.strip()
            dup_mask = id_series.duplicated(keep=False)
            dup_row_indices.update(int(i) + 1 for i in id_series.index[dup_mask])
    else:
        exact_dups = df.duplicated(keep=False)
        dup_row_indices.update(int(i) + 1 for i in df.index[exact_dups])

    # Row-level Business Rule Validation
    for idx, row in df.iterrows():
        row_num = int(idx) + 1 if isinstance(idx, (int, np.integer)) else len(violations_by_row) + 1

        # D. Duplicate record
        if row_num in dup_row_indices:
            rec_id_display = str(row.get(id_col)).strip() if id_col and pd.notna(row.get(id_col)) else f"Row #{row_num}"
            add_violation(row_num, {
                "issue_type": "Duplicate Order",
                "title": "Duplicate order detected",
                "severity": "Critical",
                "metric_name": id_col or "record",
                "actual_value": rec_id_display,
                "expected_value": "Unique record",
                "difference": "Duplicate entry",
                "explanation": f"Record '{rec_id_display}' is duplicated in this upload, which may cause double counting.",
            })

        # B. Missing required fields & invalid numeric values
        missing_cols = []
        for check_key in ("record_id", "date", "quantity", "total_amount"):
            c_name = col_map[check_key]
            if c_name and (pd.isna(row.get(c_name)) or str(row.get(c_name)).strip() == ""):
                missing_cols.append(c_name)
        if missing_cols:
            add_violation(row_num, {
                "issue_type": "Missing Required Field",
                "title": "Missing required values",
                "severity": "Warning",
                "metric_name": missing_cols[0],
                "actual_value": "Missing",
                "expected_value": "Non-empty value",
                "difference": f"{len(missing_cols)} field(s) missing",
                "explanation": f"Required field(s) missing in this record: {', '.join(missing_cols)}.",
            })

        # Invalid numeric values check
        for num_key in ("quantity", "unit_price", "total_amount", "discount_amount", "tax_amount", "shipping_fee"):
            c_name = col_map[num_key]
            if c_name and pd.notna(row.get(c_name)) and str(row.get(c_name)).strip() != "":
                if _safe_float(row.get(c_name)) is None:
                    add_violation(row_num, {
                        "issue_type": "Invalid Value",
                        "title": f"Invalid numeric value in {c_name}",
                        "severity": "Warning",
                        "metric_name": c_name,
                        "actual_value": str(row.get(c_name)),
                        "expected_value": "Valid number",
                        "difference": None,
                        "explanation": f"Field '{c_name}' contains a non-numeric value ('{row.get(c_name)}').",
                    })

        # B. Zero or negative quantity
        qty_invalid = False
        if col_map["quantity"]:
            qty_val = _safe_float(row.get(col_map["quantity"]))
            if qty_val is not None and qty_val <= 0:
                qty_invalid = True
                add_violation(row_num, {
                    "issue_type": "Invalid Quantity",
                    "title": "Invalid quantity",
                    "severity": "Critical" if qty_val < 0 else "Warning",
                    "metric_name": col_map["quantity"],
                    "actual_value": qty_val,
                    "expected_value": "> 0",
                    "difference": None,
                    "explanation": f"Order quantity is {qty_val}. Quantity must be greater than zero.",
                })

        # B. Negative unit price or recorded total
        for price_key, label in [("unit_price", "Unit price"), ("total_amount", "Recorded order total")]:
            c_name = col_map[price_key]
            if c_name:
                val = _safe_float(row.get(c_name))
                if val is not None and val < 0:
                    add_violation(row_num, {
                        "issue_type": "Invalid Amount",
                        "title": f"{label} is negative",
                        "severity": "Critical",
                        "metric_name": c_name,
                        "actual_value": val,
                        "expected_value": ">= 0",
                        "difference": val,
                        "explanation": f"{label} is {val}, which cannot be negative.",
                    })

        # C. Discount Validation (ONLY when MAX_DISCOUNT_PERCENT is explicitly configured)
        if max_discount_pct is not None and max_discount_pct > 0:
            if col_map["discount_percent"]:
                dp = _safe_float(row.get(col_map["discount_percent"]))
                if dp is not None and dp > max_discount_pct:
                    add_violation(row_num, {
                        "issue_type": "Discount Outside Limit",
                        "title": "Discount exceeds allowed limit",
                        "severity": "Warning",
                        "metric_name": col_map["discount_percent"],
                        "actual_value": f"{dp}%",
                        "expected_value": f"<= {max_discount_pct:g}%",
                        "difference": f"+{round(dp - max_discount_pct, 2)}%",
                        "explanation": f"Discount of {dp}% exceeds the configured limit of {max_discount_pct:g}%.",
                    })
            elif col_map["discount_amount"] and col_map["quantity"] and col_map["unit_price"]:
                qty_v = _safe_float(row.get(col_map["quantity"]))
                price_v = _safe_float(row.get(col_map["unit_price"]))
                da = _safe_float(row.get(col_map["discount_amount"]))
                if qty_v and price_v and da is not None and (qty_v * price_v) > 0:
                    sub = qty_v * price_v
                    pct = round((da / sub) * 100, 1)
                    if pct > max_discount_pct:
                        add_violation(row_num, {
                            "issue_type": "Discount Outside Limit",
                            "title": "Discount exceeds allowed limit",
                            "severity": "Warning",
                            "metric_name": col_map["discount_amount"],
                            "actual_value": da,
                            "expected_value": round(sub * (max_discount_pct / 100.0), 2),
                            "difference": round(da - sub * (max_discount_pct / 100.0), 2),
                            "explanation": f"Discount ({da}) is {pct}% of subtotal ({round(sub, 2)}), exceeding {max_discount_pct:g}%.",
                        })

        # A. Calculation Mismatch (record-specific formula verified on dataset)
        if formula_verified and not qty_invalid:
            calc = _compute_row_calculation(row, col_map)
            if calc is not None:
                calc_by_row[row_num] = calc
                if abs(calc["difference"]) > 0.5:
                    add_violation(row_num, {
                        "issue_type": "Order Total Mismatch",
                        "title": "Order Total Mismatch",
                        "severity": "Critical" if abs(calc["difference"]) > 50 else "Warning",
                        "metric_name": col_map["total_amount"],
                        "actual_value": calc["recorded_total"],
                        "expected_value": calc["calculated_total"],
                        "difference": calc["difference"],
                        "explanation": "The recorded order total does not match the total calculated from this order's own values.",
                        "calculation_breakdown": calc,
                    })

        # E. Date Validation
        order_dt = _parse_valid_date(row.get(col_map["date"])) if col_map["date"] else None
        ship_dt = _parse_valid_date(row.get(col_map["ship_date"])) if col_map["ship_date"] else None
        deliv_dt = _parse_valid_date(row.get(col_map["delivery_date"])) if col_map["delivery_date"] else None

        if order_dt is not None and ship_dt is not None and ship_dt < order_dt:
            add_violation(row_num, {
                "issue_type": "Invalid Date Sequence",
                "title": "Ship date is before order date",
                "severity": "Warning",
                "metric_name": col_map["ship_date"],
                "actual_value": str(ship_dt.date()),
                "expected_value": f">= {order_dt.date()}",
                "difference": f"{(ship_dt - order_dt).days} day(s)",
                "explanation": f"Shipping date ({ship_dt.date()}) is earlier than the order date ({order_dt.date()}).",
            })
        if order_dt is not None and deliv_dt is not None and deliv_dt < order_dt:
            add_violation(row_num, {
                "issue_type": "Invalid Date Sequence",
                "title": "Delivery date is before order date",
                "severity": "Warning",
                "metric_name": col_map["delivery_date"],
                "actual_value": str(deliv_dt.date()),
                "expected_value": f">= {order_dt.date()}",
                "difference": f"{(deliv_dt - order_dt).days} day(s)",
                "explanation": f"Delivery date ({deliv_dt.date()}) is earlier than the order date ({order_dt.date()}).",
            })

    # Group all issues once per affected record
    grouped_results: list[dict[str, Any]] = []
    for row_num, row_issues in violations_by_row.items():
        row_obj = df.iloc[row_num - 1]
        details = extract_row_details(row_obj, row_num, col_map)
        calc = calc_by_row.get(row_num) or (_compute_row_calculation(row_obj, col_map) if formula_verified else None)

        sorted_issues = sorted(row_issues, key=lambda x: _severity_rank(x["severity"]), reverse=True)
        primary = sorted_issues[0]
        rec_id_val = details["summary"].get("record_id") or f"Row #{row_num}"

        obs_num = _safe_float(primary.get("actual_value"))
        exp_num = _safe_float(primary.get("expected_value"))
        if obs_num is None:
            obs_num = _safe_float(details["summary"].get("total_amount")) or 0.0
        if exp_num is None:
            exp_num = 0.0

        grouped_results.append({
            "finding_category": "business_rule",
            "row_index": row_num,
            "record_key": str(rec_id_val),
            "metric_name": primary["metric_name"],
            "observed_value": obs_num,
            "expected_value": exp_num,
            "deviation_percentage": 0.0,
            "severity": primary["severity"],
            "issue_type": primary["issue_type"],
            "issue_title": primary["title"],
            "description": primary["explanation"],
            "issues": sorted_issues,
            "record_summary": details["summary"],
            "record_data": details["raw_fields"],
            "calculation_breakdown": calc,
        })

    grouped_results.sort(key=lambda r: (-_severity_rank(r["severity"]), r["row_index"]))
    return grouped_results


def serialize_anomaly_metadata(item: dict[str, Any]) -> str:
    """Serialize structured record-level validation context into Anomaly.description Text column."""
    payload = {
        "finding_category": "business_rule",
        "row_index": item.get("row_index"),
        "record_key": item.get("record_key"),
        "issue_type": item.get("issue_type"),
        "issue_title": item.get("issue_title"),
        "summary": item.get("description"),
        "issues": item.get("issues", []),
        "calculation_breakdown": item.get("calculation_breakdown"),
    }
    return json.dumps(payload, default=str)


def parse_anomaly_metadata(description: str | None) -> dict[str, Any]:
    """Parse structured metadata from Anomaly.description."""
    if not description:
        return {}
    try:
        parsed = json.loads(description)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    return {"summary": description, "legacy": True}
