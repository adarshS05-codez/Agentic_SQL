from src.schemas.dataset_schema import ColumnProposal, SchemaInferenceOutput

AMBIGUOUS_GENERIC_NAMES = {
    "amount", "amt", "value", "val", "total", "price", "cost", "rate", "score",
    "status", "flag", "type", "code", "data", "metric", "count", "qty", "number", "num",
}

ALWAYS_CLARIFY_GENERIC = {"amount", "amt", "value", "val", "total"}

DEFAULT_CLARIFICATION_OPTIONS = {
    "amount": ["Order value", "Revenue", "Salary / Payroll", "Tax / Fee", "Other"],
    "amt": ["Order value", "Revenue", "Salary / Payroll", "Tax / Fee", "Other"],
    "value": ["Monetary value", "Unit metric", "Score / Index", "Other"],
    "total": ["Gross sales", "Net revenue", "Quantity total", "Other"],
    "status": ["Order status", "Payment status", "Employee status", "Account state", "Other"],
}


def validate_schema_proposals(proposal: SchemaInferenceOutput, physical_columns: list[dict]) -> dict:
    """Validate LLM/heuristic schema output beyond Pydantic shape.
    Forces clarification when confidence is low, meaning is unknown, or column names are inherently ambiguous.
    """
    phys_map = {c["name"]: c for c in physical_columns}
    validated_cols: list[dict] = []
    ambiguous_cols: list[dict] = []

    for col in proposal.columns:
        col_dict = col.model_dump()
        col_lower = col.name.lower().strip()
        phys = phys_map.get(col.name, {})
        col_dict["physical_type"] = phys.get("data_type", col.physical_type)
        col_dict["sample_values"] = phys.get("sample_values", [])[:3]

        is_generic = col_lower in AMBIGUOUS_GENERIC_NAMES
        force_clarify = col_lower in ALWAYS_CLARIFY_GENERIC
        is_unknown = not col.proposed_meaning or col.proposed_meaning.strip().lower() == "unknown"
        low_conf = col.confidence < 0.75

        if col.status != "confirmed" and (force_clarify or col.needs_clarification or low_conf or is_unknown or (is_generic and col.confidence < 0.85)):
            col_dict["needs_clarification"] = True
            if is_unknown:
                col_dict["status"] = "unknown"
            if not col_dict.get("clarification_options"):
                col_dict["clarification_options"] = DEFAULT_CLARIFICATION_OPTIONS.get(
                    col_lower,
                    [col.proposed_meaning if not is_unknown else "Business Metric", "Category / Dimension", "Identifier", "Other"],
                )
            ambiguous_cols.append(col_dict)
        else:
            col_dict["needs_clarification"] = False

        validated_cols.append(col_dict)

    return {
        "domain": proposal.domain or "General",
        "domain_confidence": round(float(proposal.domain_confidence), 2),
        "columns": validated_cols,
        "ambiguous_columns": ambiguous_cols,
        "clarification_needed": len(ambiguous_cols) > 0,
    }
