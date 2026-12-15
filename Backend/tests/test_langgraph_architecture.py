import sys
from pathlib import Path
from fastapi import HTTPException

backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from src.database.session import SessionLocal
from src.models.user import User
from src.services.auth_service import hash_password
from src.services.ingestion_service import process_universal_import
from src.services import schema_service
from src.schemas.dataset_schema import ClarificationAnswer
from src.utils.sql_validator import validate_read_only_sql
from src.services.sql_execution_service import execute_sql_query
from src.orchestration.investigation_graph import run_investigation_graph


def _ensure_user(db, email: str, username: str) -> User:
    u = db.query(User).filter(User.email == email).first()
    if not u:
        u = User(username=username, email=email, password_hash=hash_password("TestPass123!"))
        db.add(u)
        db.commit()
        db.refresh(u)
    return u


def test_sql_safety():
    bad_queries = [
        "DROP TABLE dataset",
        "DELETE FROM dataset WHERE 1=1",
        "SELECT * FROM dataset; DROP TABLE dataset",
        "SELECT * FROM read_csv_auto('/etc/passwd')",
        "SELECT * FROM other_secret_table",
        "PRAGMA table_info('dataset')",
    ]
    for q in bad_queries:
        ok, _, err = validate_read_only_sql(q, allowed_tables={"dataset"})
        assert not ok, f"Unsafe SQL was NOT rejected: {q}"
    ok, safe_sql, err = validate_read_only_sql("SELECT product_category, SUM(total_amount) AS rev FROM dataset GROUP BY 1", {"dataset"})
    assert ok and "LIMIT" in safe_sql.upper(), f"Valid SQL failed: {err}"
    print("[OK] SQL AST validator passed all safety checks.")


def test_end_to_end():
    test_sql_safety()
    db = SessionLocal()
    try:
        user_a = _ensure_user(db, "testuser@cereon.local", "testadmin")
        user_b = _ensure_user(db, "otheruser@cereon.local", "otheruser")

        # 1. Create a temporary CSV with an ambiguous 'amount' column & semicolon delimiter
        ambig_csv = backend_dir / "uploads" / "test_ambiguous_semicolon.csv"
        ambig_csv.parent.mkdir(parents=True, exist_ok=True)
        ambig_csv.write_text("txn_id;amount;category;date\nT1;500;Food;2026-10-01\nT2;700;Travel;2026-10-02\n", encoding="utf-8")

        batch_ambig, res_ambig = process_universal_import(db, user_a.id, ambig_csv, "test_ambiguous_semicolon.csv")
        assert res_ambig["schema"]["clarification_needed"] is True, "Expected clarification for ambiguous 'amount'"
        print(f"[OK] Ambiguous 'amount' flagged for clarification (Batch {batch_ambig.id}).")

        # Confirm meaning & verify persistence
        updated = schema_service.confirm_dataset_schema(
            dataset_id=batch_ambig.id,
            user_id=user_a.id,
            answers=[ClarificationAnswer(column_name="amount", meaning="other", custom_text="Expense reimbursement")],
            db=db,
        )
        amt_col = next(c for c in updated["columns"] if c["name"] == "amount")
        assert amt_col["confirmed_meaning"] == "Expense reimbursement" and amt_col["status"] == "confirmed"
        print("[OK] User clarification persisted cleanly ('Expense reimbursement').")

        # 2. Cross-user isolation test
        try:
            schema_service.get_dataset_schema(batch_ambig.id, user_b.id, db)
            raise AssertionError("Cross-user schema access should have failed!")
        except HTTPException as exc:
            assert exc.status_code == 404
        print("[OK] Cross-user dataset isolation enforced (404).")

        # 3. Create temporary sales CSV & test DuckDB + LangGraph Supervisor multi-agent flows
        sales_csv = backend_dir / "uploads" / "test_store_sales.csv"
        sales_csv.write_text(
            "order_id,order_date,customer_name,product_category,product_name,quantity,unit_price,total_amount,payment_method,order_status\n"
            "ORD-1001,2026-10-01,Aarav,Electronics,Headphones,1,2499,2499,UPI,Delivered\n"
            "ORD-1002,2026-10-02,Priya,Clothing,Shirt,2,1200,2400,Credit Card,Delivered\n"
            "ORD-1003,2026-10-03,Rohan,Home Goods,Mug,1,800,800,UPI,Delivered\n"
            "ORD-1004,2026-10-04,Vikram,Fitness,Yoga Mat,1,1300,1300,COD,Delivered\n"
            "ORD-1005,2026-10-05,Rajat,Electronics,Display,1,295000,295000,Credit Card,Delivered\n"
            "ORD-1006,2026-10-06,Rahul,Electronics,USB Hub,85,1299,110415,Credit Card,Processing\n",
            encoding="utf-8",
        )
        batch_sales, _ = process_universal_import(db, user_a.id, sales_csv, "test_store_sales.csv")

        # Direct DuckDB SQL check
        sql_out = execute_sql_query(user_a.id, batch_sales.id, "SELECT COUNT(*) AS cnt, SUM(total_amount) AS rev FROM dataset", db)
        assert sql_out["ok"] and sql_out["rows"][0]["cnt"] == 6
        print(f"[OK] DuckDB SQL execution verified: {sql_out['rows'][0]}")

        # Query A: Profiling-only route
        state_a = run_investigation_graph("How many rows and columns are in my dataset?", user_a.id, batch_sales.id, db)
        assert "data_profiling" in state_a["selected_agents"]
        print(f"[OK] Query A routed to {state_a['selected_agents']} -> {state_a['final_answer'][:120]}...")

        # Query B: SQL Analyst route
        state_b = run_investigation_graph("What is the total revenue by product_category?", user_a.id, batch_sales.id, db)
        assert "sql_analyst" in state_b["selected_agents"]
        print(f"[OK] Query B routed to {state_b['selected_agents']} -> {state_b['final_answer'][:120]}...")

        # Query C: Multi-agent sequential (SQL -> Anomaly -> Visualization)
        state_c = run_investigation_graph(
            "Show revenue by product_category with a chart and check for unusual anomalies",
            user_a.id,
            batch_sales.id,
            db,
        )
        print(f"[OK] Query C routed to {state_c['selected_agents']}")
        print(f"     Chart points: {(state_c.get('visualization_result') or {}).get('points_count', 0)}")
        print(f"     Final answer: {state_c['final_answer'][:150]}...")

        print("\n*** ALL LANGGRAPH SUPERVISOR & SECURITY TESTS PASSED! ***")
    finally:
        db.close()
        for tmp in (backend_dir / "uploads").glob("test_*.csv"):
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    test_end_to_end()
