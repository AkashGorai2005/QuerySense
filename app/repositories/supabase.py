"""PostgreSQL storage adapter for QuerySense.

Matches app/repositories/base.py. Uses the *existing* Supabase SQL migration;
never creates or changes tables. Connection details come from .env, not code.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError


_TICKET_COLUMNS = """
    SELECT t.id AS ticket_id, t.user_id, t.subject, t.description,
           p.predicted_category, t.final_category, t.status,
           p.model_version, t.created_at
    FROM public.tickets AS t
    JOIN public.predictions AS p ON p.ticket_id = t.id
"""


def _public_ticket(row) -> dict:
    data = dict(row._mapping)
    data.pop("user_id", None)
    if isinstance(data.get("created_at"), datetime):
        data["created_at"] = data["created_at"].isoformat()
    return data


class SupabaseRepository:
    """Flask server-side adapter; access is restricted in app/routes.py.

    An ordinary PostgreSQL connection may bypass RLS. Never expose this
    connection/credentials to a browser. Use a dedicated least-privileged
    database role before production deployment.
    """

    def __init__(self, database_url: str):
        if not database_url:
            raise ValueError("DATABASE_URL is required")
        self.engine = create_engine(
            database_url,
            pool_pre_ping=True,
            pool_size=3,
            max_overflow=2,
            connect_args={"connect_timeout": 10},
        )

    def create_user(self, email: str, password_hash: str, role: str) -> dict:
        try:
            with self.engine.begin() as connection:
                row = connection.execute(text("""
                    INSERT INTO public.users (email, password_hash, role)
                    VALUES (:email, :password_hash, :role)
                    RETURNING id, email, password_hash, role
                """), {"email": email, "password_hash": password_hash, "role": role}).one()
                return dict(row._mapping)
        except IntegrityError as exc:
            raise ValueError("User could not be created (duplicate email or invalid role)") from exc

    def find_user_by_email(self, email: str) -> dict | None:
        with self.engine.connect() as connection:
            row = connection.execute(text("""
                SELECT id, email, password_hash, role FROM public.users
                WHERE email = :email
            """), {"email": email}).mappings().first()
            return dict(row) if row is not None else None

    def find_user_by_id(self, user_id: int) -> dict | None:
        with self.engine.connect() as connection:
            row = connection.execute(text("""
                SELECT id, email, password_hash, role FROM public.users
                WHERE id = :user_id
            """), {"user_id": user_id}).mappings().first()
            return dict(row) if row is not None else None

    def create_ticket(self, user_id: int, subject: str, description: str,
                      category: str, model_version: str) -> dict:
        # Both inserts succeed or both roll back.
        with self.engine.begin() as connection:
            ticket_id = connection.execute(text("""
                INSERT INTO public.tickets (user_id, subject, description)
                VALUES (:user_id, :subject, :description)
                RETURNING id
            """), {"user_id": user_id, "subject": subject,
                   "description": description}).scalar_one()
            connection.execute(text("""
                INSERT INTO public.predictions
                    (ticket_id, predicted_category, model_version)
                VALUES (:ticket_id, :category, :model_version)
            """), {"ticket_id": ticket_id, "category": category,
                   "model_version": model_version})
            row = connection.execute(text(
                _TICKET_COLUMNS + " WHERE t.id = :ticket_id"
            ), {"ticket_id": ticket_id}).one()
            return _public_ticket(row)

    def list_tickets(self, user_id: int, is_admin: bool) -> list[dict]:
        # Never rely on a client-provided user ID; the route derives it from JWT.
        condition = "" if is_admin else " WHERE t.user_id = :user_id"
        with self.engine.connect() as connection:
            rows = connection.execute(text(
                _TICKET_COLUMNS + condition + " ORDER BY t.id DESC"
            ), {"user_id": user_id}).all()
            return [_public_ticket(row) for row in rows]

    def get_ticket(self, ticket_id: int, user_id: int, is_admin: bool) -> dict | None:
        condition = "" if is_admin else " AND t.user_id = :user_id"
        with self.engine.connect() as connection:
            row = connection.execute(text(
                _TICKET_COLUMNS + " WHERE t.id = :ticket_id" + condition
            ), {"ticket_id": ticket_id, "user_id": user_id}).first()
            return _public_ticket(row) if row is not None else None

    def admin_update(self, ticket_id: int, changed_by: int,
                     changes: dict[str, Any]) -> dict | None:
        # The admin role must be checked by the Flask API before calling here.
        with self.engine.begin() as connection:
            old = connection.execute(text("""
                SELECT status, final_category FROM public.tickets
                WHERE id = :ticket_id FOR UPDATE
            """), {"ticket_id": ticket_id}).mappings().first()
            if old is None:
                return None
            new_status = changes.get("status", old["status"])
            new_category = changes.get("final_category", old["final_category"])
            if new_status != old["status"] or new_category != old["final_category"]:
                connection.execute(text("""
                    UPDATE public.tickets
                    SET status = :status, final_category = :final_category,
                        updated_at = now()
                    WHERE id = :ticket_id
                """), {"status": new_status, "final_category": new_category,
                       "ticket_id": ticket_id})
                connection.execute(text("""
                    INSERT INTO public.ticket_history
                        (ticket_id, changed_by, old_status, new_status,
                         old_final_category, new_final_category)
                    VALUES
                        (:ticket_id, :changed_by, :old_status, :new_status,
                         :old_category, :new_category)
                """), {"ticket_id": ticket_id, "changed_by": changed_by,
                       "old_status": old["status"], "new_status": new_status,
                       "old_category": old["final_category"],
                       "new_category": new_category})
            row = connection.execute(text(
                _TICKET_COLUMNS + " WHERE t.id = :ticket_id"
            ), {"ticket_id": ticket_id}).one()
            return _public_ticket(row)

    def close(self) -> None:
        self.engine.dispose()
