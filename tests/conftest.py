import pytest
from werkzeug.security import generate_password_hash
from app import create_app
from app.repositories.memory import MemoryRepository


@pytest.fixture
def store():
    store = MemoryRepository()
    store.create_user("a@example.test", generate_password_hash("customer-test-password"), "customer")
    store.create_user("b@example.test", generate_password_hash("customer-b-password"), "customer")
    store.create_user("admin@example.test", generate_password_hash("admin-test-password"), "admin")
    return store


@pytest.fixture
def app(store):
    return create_app({
        "TESTING": True,
        "JWT_SECRET_KEY": "very_long_secret_for_testing_at_least_32_bytes",
        "CLASSIFIER_MODE": "mock",
        "CATEGORY_LABELS": "Billing|Technical Support|Account Management|Product Information|Service Issues",
    }, repository=store)


@pytest.fixture
def client(app):
    return app.test_client()


def credentials(client, email, password):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.json
    return {"Authorization": "Bearer " + response.json["access_token"]}


@pytest.fixture
def customer_headers(client):
    return credentials(client, "a@example.test", "customer-test-password")


@pytest.fixture
def second_customer_headers(client):
    return credentials(client, "b@example.test", "customer-b-password")


@pytest.fixture
def admin_headers(client):
    return credentials(client, "admin@example.test", "admin-test-password")
