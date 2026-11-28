"""Temporary in-memory data store. ALL state resets when the Python process restarts."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from threading import RLock


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class MemoryRepository:
    def __init__(self):
        self._lock = RLock()
        self._users = {}
        self._users_by_email = {}
        self._tickets = {}
        self._history = []
        self._next_user_id = 1
        self._next_ticket_id = 1

    def create_user(self, email: str, password_hash: str, role: str) -> dict:
        with self._lock:
            if email in self._users_by_email:
                raise ValueError("Email already registered")
            user = {"id": self._next_user_id, "email": email, "password_hash": password_hash, "role": role}
            self._users[user["id"]] = user
            self._users_by_email[email] = user["id"]
            self._next_user_id += 1
            return deepcopy(user)

    def find_user_by_email(self, email: str) -> dict | None:
        with self._lock:
            user_id = self._users_by_email.get(email)
            return deepcopy(self._users[user_id]) if user_id else None

    def find_user_by_id(self, user_id: int) -> dict | None:
        with self._lock:
            user = self._users.get(user_id)
            return deepcopy(user) if user else None

    @staticmethod
    def _public(ticket: dict) -> dict:
        return {k: deepcopy(ticket[k]) for k in (
            "ticket_id", "subject", "description", "predicted_category", "final_category",
            "status", "model_version", "created_at"
        )}

    def create_ticket(self, user_id: int, subject: str, description: str, category: str, model_version: str) -> dict:
        with self._lock:
            if user_id not in self._users:
                raise ValueError("Invalid user")
            ticket_id = self._next_ticket_id
            ticket = {
                "ticket_id": ticket_id,
                "user_id": user_id,
                "subject": subject,
                "description": description,
                "status": "Open",
                "predicted_category": category,
                "final_category": None,
                "model_version": model_version,
                "created_at": now_iso(),
                "updated_at": now_iso(),
            }
            # Single lock-protected update; later SQL repo must use ONE transaction for ticket+prediction.
            self._tickets[ticket_id] = ticket
            self._next_ticket_id += 1
            return self._public(ticket)

    def list_tickets(self, user_id: int, is_admin: bool) -> list[dict]:
        with self._lock:
            allowed = [t for t in self._tickets.values() if is_admin or t["user_id"] == user_id]
            return [self._public(t) for t in sorted(allowed, key=lambda t: t["ticket_id"], reverse=True)]

    def get_ticket(self, ticket_id: int, user_id: int, is_admin: bool) -> dict | None:
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None or (not is_admin and ticket["user_id"] != user_id):
                return None
            return self._public(ticket)

    def admin_update(self, ticket_id: int, changed_by: int, changes: dict) -> dict | None:
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if ticket is None:
                return None
            old_status = ticket["status"]
            old_category = ticket["final_category"]
            new_status = changes.get("status", old_status)
            new_category = changes.get("final_category", old_category)
            if new_status != old_status or new_category != old_category:
                ticket["status"] = new_status
                ticket["final_category"] = new_category
                ticket["updated_at"] = now_iso()
                self._history.append({
                    "ticket_id": ticket_id, "changed_by": changed_by,
                    "old_status": old_status, "new_status": new_status,
                    "old_final_category": old_category, "new_final_category": new_category,
                    "changed_at": now_iso(),
                })
            return self._public(ticket)

    def get_history_for_testing(self) -> list[dict]:
        with self._lock:
            return deepcopy(self._history)
