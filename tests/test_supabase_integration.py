
import os
from uuid import uuid4

import pytest
from sqlalchemy import text
from werkzeug.security import generate_password_hash

from app import create_app


@pytest.mark.skipif(
    os.getenv("RUN_SUPABASE_TESTS") != "1",
    reason="Supabase integration tests require explicit opt-in",
)
def test_supabase_ticket_creation_and_cleanup():

    app = create_app(
        test_config={
            "TESTING": True,
            "STORAGE_BACKEND": "supabase",
        }
    )

    repo = app.extensions["ticket_repository"]

    assert type(repo).__name__ == "SupabaseRepository"

    # Generate a unique test email
    email = f"qs-test-{uuid4().hex}@example.invalid"

    user_id = None

    try:
        # 1. Create a temporary customer
        user = repo.create_user(
            email,
            generate_password_hash("temporary-test-password"),
            "customer",
        )

        user_id = user["id"]

        # 2. Create a ticket
        ticket = repo.create_ticket(
            user_id,
            "Automated integration test",
            "This ticket verifies Supabase database storage.",
            "Billing",
            "integration-test-v1",
        )

        ticket_id = ticket["ticket_id"]

        # 3. Verify database persistence
        with repo.engine.connect() as connection:
            saved = connection.execute(
                text("""
                    SELECT
                        t.id,
                        t.user_id,
                        t.status,
                        p.predicted_category,
                        p.model_version
                    FROM public.tickets AS t
                    JOIN public.predictions AS p
                        ON p.ticket_id = t.id
                    WHERE t.id = :ticket_id
                """),
                {"ticket_id": ticket_id},
            ).mappings().first()

        assert saved is not None
        assert saved["user_id"] == user_id
        assert saved["status"] == "Open"
        assert saved["predicted_category"] == "Billing"
        assert saved["model_version"] == "integration-test-v1"

    finally:
        # 4. Clean up only this test customer's data
        if user_id is not None:
            with repo.engine.begin() as connection:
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

                connection.execute(
                    text("""
                        DELETE FROM public.users
                        WHERE id = :user_id
                    """),
                    params,
                )
