from datetime import datetime, timedelta, timezone
import os
import tempfile

_test_db_file = os.path.join(tempfile.gettempdir(), "rfq_auction_test.db")
if os.path.exists(_test_db_file):
    os.remove(_test_db_file)
os.environ["DATABASE_URL"] = f"sqlite:///{_test_db_file}"

from fastapi.testclient import TestClient

from main import api

client = TestClient(api)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_register_login_and_rfq_lifecycle():
    buyer_res = client.post(
        "/api/auth/register",
        json={
            "email": "buyer@example.com",
            "password": "StrongPassword123!",
            "name": "Buyer One",
            "role": "BUYER",
        },
    )
    assert buyer_res.status_code == 200
    buyer_token = buyer_res.json()["access_token"]
    assert buyer_res.json()["user"]["role"] == "BUYER"

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {buyer_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "buyer@example.com"

    now = datetime.now(timezone.utc)
    rfq_res = client.post(
        "/api/rfqs",
        headers={"Authorization": f"Bearer {buyer_token}"},
        json={
            "reference_id": "RFQ-2026-001",
            "title": "Steel Framing Supply",
            "description": "Reverse auction for structural steel delivery",
            "pickup_date": (now + timedelta(days=7)).isoformat(),
            "bid_start_time": (now + timedelta(hours=1)).isoformat(),
            "bid_close_time": (now + timedelta(hours=4)).isoformat(),
            "forced_bid_close_time": (now + timedelta(hours=5)).isoformat(),
        },
    )
    assert rfq_res.status_code == 200
    assert rfq_res.json()["reference_id"] == "RFQ-2026-001"

    rfqs_list = client.get("/api/rfqs")
    assert rfqs_list.status_code == 200
    assert len(rfqs_list.json()) >= 1
