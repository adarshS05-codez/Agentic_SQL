import re
from typing import Any

DOMAINS = {
    "HR": [
        "employee", "emp_id", "salary", "department", "dept", "joining_date",
        "hire_date", "designation", "role", "leave", "attrition", "appraisal", "bonus"
    ],
    "E-commerce": [
        "order", "order_id", "customer", "product", "sku", "unit_price", "discount",
        "line_total", "payment_status", "delivery", "shipping", "cart", "return"
    ],
    "Sales": [
        "lead", "deal", "opportunity", "revenue", "sales_rep", "quota", "pipeline",
        "stage", "close_date", "commission", "client", "contract"
    ],
    "Finance": [
        "transaction", "account", "balance", "debit", "credit", "ledger", "invoice",
        "tax", "expense", "budget", "profit", "loss", "asset", "liability"
    ],
    "Education": [
        "student", "roll_number", "grade", "marks", "score", "course", "subject",
        "attendance", "semester", "faculty", "gpa", "exam"
    ],
    "Inventory": [
        "stock", "warehouse", "reorder_level", "batch_no", "supplier", "vendor",
        "quantity_on_hand", "shelf_life", "expiry", "bin", "procurement"
    ]
}


def infer_dataset_domain(column_names: list[str]) -> tuple[str, float]:
    col_str = " ".join([c.lower().replace("_", " ") for c in column_names])
    scores: dict[str, int] = {domain: 0 for domain in DOMAINS}

    for domain, keywords in DOMAINS.items():
        for kw in keywords:
            if re.search(rf"\b{kw}\b", col_str):
                scores[domain] += 2
            elif kw in col_str:
                scores[domain] += 1

    best_domain = max(scores, key=scores.get)
    best_score = scores[best_domain]

    if best_score == 0:
        return "General", 0.5
    confidence = min(round(best_score / (len(column_names) * 1.5), 2), 0.95)
    return best_domain, max(confidence, 0.6)


def infer_column_roles(columns_profile: list[dict]) -> list[dict]:
    roles = []

    for col in columns_profile:
        name = col["name"].lower().strip()
        is_numeric = col.get("is_numeric", False)
        is_datetime = col.get("is_datetime", False)
        unique_count = col.get("unique_count", 0)
        total_rows = col.get("total_rows", 1)

        # 1. Identifier
        if any(term in name for term in ["_id", "id", "uuid", "code", "roll_no", "emp_no", "sku"]) and not is_numeric:
            role = "id"
            conf = 0.9
        elif name.endswith("id") or name.startswith("id_"):
            role = "id"
            conf = 0.85
        # 2. Date
        elif is_datetime or any(term in name for term in ["date", "time", "timestamp", "year", "month", "day", "created_at", "updated_at"]):
            role = "date"
            conf = 0.9
        # 3. Status / Flag
        elif any(term in name for term in ["status", "is_", "has_", "flag", "state", "stage", "active", "approved"]):
            role = "status"
            conf = 0.85
        # 4. Numeric Metric
        elif is_numeric:
            if any(term in name for term in ["id", "code", "zip", "pincode", "year"]):
                role = "id" if "id" in name or "code" in name else "dimension"
                conf = 0.7
            else:
                role = "metric"
                conf = 0.9
        # 5. Categorical Dimension
        elif unique_count <= 100:
            role = "dimension"
            conf = 0.85
        # 6. Free text / Notes
        else:
            role = "text"
            conf = 0.7

        # Check ambiguity
        is_ambiguous = conf < 0.75

        roles.append({
            "name": col["name"],
            "inferred_role": role,
            "confidence": conf,
            "is_ambiguous": is_ambiguous,
            "suggested_label": col["name"].replace("_", " ").title()
        })

    return roles


def analyze_dataset_semantics(df_profile: dict) -> dict:
    cols = [c["name"] for c in df_profile.get("columns", [])]
    domain, domain_conf = infer_dataset_domain(cols)
    column_roles = infer_column_roles(df_profile.get("columns", []))

    ambiguous_cols = [c["name"] for c in column_roles if c["is_ambiguous"]]

    return {
        "domain": domain,
        "domain_confidence": domain_conf,
        "column_roles": column_roles,
        "ambiguous_columns": ambiguous_cols,
        "has_ambiguity": len(ambiguous_cols) > 0,
        "clarification_prompt": (
            f"The dataset appears to be '{domain}' data. However, columns {ambiguous_cols} "
            "have multiple possible interpretations. Please clarify their business meaning."
            if ambiguous_cols else None
        )
    }

