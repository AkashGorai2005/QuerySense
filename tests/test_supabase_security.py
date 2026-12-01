
import os
from uuid import uuid4

import pytest
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from app import create_app


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_TESTS") != "1",
    reason="Supabase tests require explicit opt-in",
)
def test_supabase_security_and_roles():
    app = create_app(
        test_config={
            "TESTING": True,
            "STORAGE_BACKEND": "supabase",
        }
    )

    repo = app.extensions["ticket_repository"]
    client = app.test_client()

    assert type(repo).__name__ == "SupabaseRepository"

    accounts = {}
    created_user_ids = []

    def login_as(name):
        account = accounts[name]

        response = client.post(
            "/api/auth/login",
            json={
                "email": account["email"],
                "password": account["password"],
            },
        )

        assert response.status_code == 200

        data = response.get_json() or {}
        token = data.get("access_token") or data.get("token")

        if not token and isinstance(data.get("data"), dict):
            token = data["data"].get("access_token")

        assert token, "JWT token missing"

        return {"Authorization": f"Bearer {token}"}

    try:
        # Create three temporary users
        for name, role in [
            ("customer_a", "customer"),
            ("customer_b", "customer"),
            ("admin", "admin"),
        ]:
            email = f"qs-security-{uuid4().hex}@example.invalid"
            password = uuid4().hex

            user = repo.create_user(
                email,
                generate_password_hash(password),
                role,
            )

            created_user_ids.append(user["id"])

            accounts[name] = {
                "id": user["id"],
                "email": email,
                "password": password,
            }

        # Create a ticket belonging to Customer A
        ticket = repo.create_ticket(
            accounts["customer_a"]["id"],
            "Security integration test",
            "This ticket belongs only to customer A.",
            "Billing",
            "security-test-v1",
        )

        ticket_id = ticket["ticket_id"]

        # Log in as all three users
        customer_a_headers = login_as("customer_a")
        customer_b_headers = login_as("customer_b")
        admin_headers = login_as("admin")

        # Test 1: No authentication
        response = client.get(f"/api/tickets/{ticket_id}")
        assert response.status_code == 401

        # Test 2: Customer A can view their own ticket
        response = client.get(
            f"/api/tickets/{ticket_id}",
            headers=customer_a_headers,
        )
        assert response.status_code == 200

        # Test 3: Customer B cannot see A's ticket in list
        response = client.get(
            "/api/tickets",
            headers=customer_b_headers,
        )
        assert response.status_code == 200

        items = response.get_json()["items"]
        assert all(
            item["ticket_id"] != ticket_id
            for item in items
        )

        # Test 4: Customer B cannot open A's ticket
        response = client.get(
            f"/api/tickets/{ticket_id}",
            headers=customer_b_headers,
        )
        assert response.status_code in (403, 404)

        # Test 5: Customer A cannot perform admin update
        response = client.patch(
            f"/api/admin/tickets/{ticket_id}",
            headers=customer_a_headers,
            json={"status": "In Progress"},
        )
        assert response.status_code == 403

        # Test 6: Admin can update ticket
        response = client.patch(
            f"/api/admin/tickets/{ticket_id}",
            headers=admin_headers,
            json={"status": "In Progress"},
        )
        assert response.status_code == 200

        # Verify database status and audit history
        with repo.engine.connect() as connection:
            status = connection.execute(
                text("""
                    SELECT status
                    FROM public.tickets
                    WHERE id = :ticket_id
                """),
                {"ticket_id": ticket_id},
            ).scalar_one()

            history_count = connection.execute(
                text("""
                    SELECT COUNT(*)
                    FROM public.ticket_history
                    WHERE ticket_id = :ticket_id
                      AND old_status = 'Open'
                      AND new_status = 'In Progress'
                """),
                {"ticket_id": ticket_id},
            ).scalar_one()

        assert status == "In Progress"
        assert history_count >= 1

        print("\nAll Supabase security checks passed!")

    finally:
        # Remove only records belonging to temporary users
        with repo.engine.begin() as connection:
            for user_id in created_user_ids:
                params = {"user_id": user_id}

                connection.execute(
                    text("""
                        DELETE FROM public.ticket_history
                        WHERE ticket_id IN (
                            SELECT id FROM public.tickets
                            WHERE user_id = :user_id
                        )
                    """),
                    params,
                )

                connection.execute(
                    text("""
                        DELETE FROM public.predictions
                        WHERE ticket_id IN (
                            SELECT id FROM public.tickets
                            WHERE user_id = :user_id
                        )
                    """),
                    params,
                )

                connection.execute(
                    text("""
                        DELETE FROM public.tickets
                        WHERE user_id = :user_id
                    """),
                    params,
                )

            for user_id in created_user_ids:
                connection.execute(
                    text("""
                        DELETE FROM public.users
                        WHERE id = :user_id
                    """),
                    {"user_id": user_id},
                )
