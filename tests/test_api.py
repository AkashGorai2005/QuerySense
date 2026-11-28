from app.services.classifier import ModelUnavailable


def submit(client, headers, subject="Payment help", description="Money deducted but payment pending"):
    return client.post("/api/tickets", headers=headers, json={"subject": subject, "description": description})


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json == {"status": "ok"}


def test_login_valid_and_wrong_password(client):
    good = client.post("/api/auth/login", json={"email": "a@example.test", "password": "customer-test-password"})
    assert good.status_code == 200
    assert good.json["role"] == "customer"
    assert isinstance(good.json["access_token"], str)
    wrong = client.post("/api/auth/login", json={"email": "a@example.test", "password": "incorrect-password"})
    assert wrong.status_code == 401


def test_auth_required_and_invalid_token(client):
    unauth = client.get("/api/tickets")
    assert unauth.status_code == 401 and "error" in unauth.json
    bad = client.get("/api/tickets", headers={"Authorization": "Bearer invalid"})
    assert bad.status_code == 401 and "error" in bad.json


def test_create_and_read_ticket(client, customer_headers):
    created = submit(client, customer_headers)
    assert created.status_code == 201
    assert created.json["predicted_category"] == "Billing"
    assert created.json["model_version"] == "mock-development"
    assert created.json["final_category"] is None
    assert created.json["status"] == "Open"
    tid = created.json["ticket_id"]
    read = client.get(f"/api/tickets/{tid}", headers=customer_headers)
    assert read.status_code == 200
    assert read.json["ticket_id"] == tid
    assert read.json["subject"] == "Payment help"
    assert "created_at" in read.json
    assert len(client.get("/api/tickets", headers=customer_headers).json["items"]) == 1


def test_validation_rejects_invalid_inputs(client, customer_headers):
    for payload in (
        {"subject": "", "description": "Hello"},
        {"subject": " " * 30, "description": "Hello"},
        {"subject": "x" * 201, "description": "Hello"},
        {"subject": "Ok", "description": "x" * 5001},
        {"subject": "Ok", "description": 42},
        {"subject": "Ok"},
        {"subject": "Ok", "description": "Fine", "user_id": 3},
    ):
        r = client.post("/api/tickets", headers=customer_headers, json=payload)
        assert r.status_code == 400, (payload, r.json)
    assert client.get("/api/tickets", headers=customer_headers).json["items"] == []


def test_customer_ownership_and_admin_visibility(client, customer_headers, second_customer_headers, admin_headers):
    tid = submit(client, customer_headers).json["ticket_id"]
    assert client.get("/api/tickets", headers=second_customer_headers).json["items"] == []
    assert client.get(f"/api/tickets/{tid}", headers=second_customer_headers).status_code == 404
    assert client.get(f"/api/tickets/{tid}", headers=admin_headers).status_code == 200
    assert len(client.get("/api/tickets", headers=admin_headers).json["items"]) == 1


def test_admin_permissions_and_audit(client, customer_headers, admin_headers, store):
    tid = submit(client, customer_headers).json["ticket_id"]
    url = f"/api/admin/tickets/{tid}"
    assert client.patch(url, headers=customer_headers, json={"status": "Resolved"}).status_code == 403
    assert client.patch(url, headers=admin_headers, json={"status": "Invalid"}).status_code == 400
    assert client.patch(url, headers=admin_headers, json={"final_category": "Unknown"}).status_code == 400
    assert client.patch(url, headers=admin_headers, json={}).status_code == 400
    assert len(store.get_history_for_testing()) == 0
    changed = client.patch(url, headers=admin_headers, json={"status": "In Progress", "final_category": "Technical Support"})
    assert changed.status_code == 200
    assert changed.json["status"] == "In Progress"
    assert changed.json["final_category"] == "Technical Support"
    assert changed.json["predicted_category"] == "Billing"
    audit = store.get_history_for_testing()
    assert len(audit) == 1
    assert audit[0]["old_status"] == "Open" and audit[0]["new_status"] == "In Progress"
    assert audit[0]["old_final_category"] is None
    assert audit[0]["new_final_category"] == "Technical Support"


def test_missing_real_model_does_not_create_ticket(app, client, customer_headers):
    service = app.extensions["classifier_service"]
    service.mode = "real"
    service.path = __import__("pathlib").Path("/nonexistent/model/path.joblib")
    result = submit(client, customer_headers)
    assert result.status_code == 503
    assert client.get("/api/tickets", headers=customer_headers).json["items"] == []


def test_admin_cannot_create_customer_ticket(client, admin_headers):
    result = submit(client, admin_headers)
    assert result.status_code == 403


def test_unavailable_ticket(client, customer_headers, admin_headers):
    assert client.get("/api/tickets/999", headers=customer_headers).status_code == 404
    assert client.patch("/api/admin/tickets/999", headers=admin_headers, json={"status": "Resolved"}).status_code == 404


def test_data_resets_between_in_memory_instances(client, customer_headers):
    assert submit(client, customer_headers).status_code == 201
    # This project's current memory storage is intentionally nonpersistent.
    from app.repositories.memory import MemoryRepository
    assert MemoryRepository().list_tickets(user_id=1, is_admin=True) == []
