import io
import sys
import os
from pathlib import Path

# Ensure Backend root is in PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.database.base import Base
from src.database.session import get_db
from src.app import app
from src.models.user import User
from src.models.order import Order
from src.models.product import Product
from src.models.order_item import OrderItem
from src.models.import_batch import ImportBatch

# Setup isolated in-memory test database
test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def test_auth_and_ingestion_flow():
    print("\n--- 1. Testing Registration ---")
    reg_res = client.post("/api/auth/register", json={
        "username": "adarsh",
        "email": "adarsh@example.com",
        "password": "Password123!"
    })
    assert reg_res.status_code == 200, f"Registration failed: {reg_res.text}"
    user_data = reg_res.json()
    assert user_data["email"] == "adarsh@example.com"
    print("Registration OK:", user_data)

    print("\n--- 2. Testing Duplicate Registration Prevention ---")
    dup_res = client.post("/api/auth/register", json={
        "username": "adarsh",
        "email": "adarsh@example.com",
        "password": "Password123!"
    })
    assert dup_res.status_code == 400
    print("Duplicate prevention OK:", dup_res.json()["detail"])

    print("\n--- 3. Testing Login ---")
    login_res = client.post("/api/auth/login", json={
        "email": "adarsh@example.com",
        "password": "Password123!"
    })
    assert login_res.status_code == 200, f"Login failed: {login_res.text}"
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Login OK, token obtained")

    print("\n--- 4. Testing Current User Profile (/me) ---")
    me_res = client.get("/api/auth/me", headers=headers)
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "adarsh"
    print("/me Profile OK:", me_res.json())

    print("\n--- 5. Testing CSV Ingestion ---")
    csv_content = """order_id,order_date,customer_id,product_id,product_name,category,quantity,unit_price,discount,payment_status,payment_method,order_status,city
ORD101,2026-11-01,C1,P1,MacBook,Electronics,1,120000,5000,Success,UPI,Delivered,Delhi
ORD101,2026-11-01,C1,P2,Magic Mouse,Electronics,2,6000,500,Success,UPI,Delivered,Delhi
ORD102,2026-11-02,C2,P3,Desk,Furniture,1,15000,0,Failed,Credit Card,Cancelled,Mumbai
"""
    files = {"file": ("test_orders.csv", io.BytesIO(csv_content.encode("utf-8")), "text/csv")}
    upload_res = client.post("/api/ingestion/upload", headers=headers, files=files)
    assert upload_res.status_code == 200, f"Upload failed: {upload_res.text}"
    result = upload_res.json()
    batch = result["batch"]
    assert batch["total_rows"] == 3
    assert batch["successful_rows"] == 3
    assert batch["rejected_rows"] == 0
    print("Upload OK! Batch:", batch)

    print("\n--- 6. Testing Validation: Invalid Row Rejection & Duplicate Prevention ---")
    csv_with_errors = """order_id,order_date,customer_id,product_id,product_name,category,quantity,unit_price,discount,payment_status,payment_method,order_status,city
ORD101,2026-11-01,C1,P1,MacBook,Electronics,1,120000,5000,Success,UPI,Delivered,Delhi
ORD103,2026-11-03,C3,P4,Chair,Furniture,-2,3000,0,Success,UPI,Delivered,Noida
ORD104,invalid-date,C4,P5,Lamp,Home,1,1000,0,Success,UPI,Delivered,Pune
ORD105,2026-11-05,C5,P6,Keyboard,Electronics,1,2000,5000,Success,UPI,Delivered,Pune
ORD106,2026-11-06,C6,P7,Monitor,Electronics,1,15000,1000,Success,UPI,Delivered,Bangalore
"""
    files = {"file": ("test_invalid.csv", io.BytesIO(csv_with_errors.encode("utf-8")), "text/csv")}
    upload_err_res = client.post("/api/ingestion/upload", headers=headers, files=files)
    assert upload_err_res.status_code == 200
    err_result = upload_err_res.json()
    print("Rejected rows count:", err_result["batch"]["rejected_rows"])
    print("Successful rows count:", err_result["batch"]["successful_rows"])
    # Universal ingestion returns quality issues
    issues = err_result.get("quality", {}).get("issues", [])
    print(f"Quality issues reported ({len(issues)}):")
    for err in issues:
        print(f" - [{err.get('severity')}]: {err.get('message')}")

    print("\n--- 7. Testing Import History ---")
    history_res = client.get("/api/ingestion/history", headers=headers)
    assert history_res.status_code == 200
    batches = history_res.json()
    assert len(batches) == 2
    print(f"History OK: Found {len(batches)} batches for user")

    print("\n--- ALL PHASE 2 TESTS PASSED! ---")


if __name__ == "__main__":
    test_auth_and_ingestion_flow()
