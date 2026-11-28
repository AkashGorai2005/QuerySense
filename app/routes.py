"""Six Phase 1 endpoints compatible with the provided OpenAPI contract."""
from __future__ import annotations

from functools import wraps

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from werkzeug.security import check_password_hash

from .errors import ApiError
from .services.classifier import ModelUnavailable

api = Blueprint("querysense", __name__)
ALLOWED_STATUSES = {"Open", "In Progress", "Resolved"}


def repo():
    return current_app.extensions["ticket_repository"]


def bad_request(message):
    raise ApiError(400, "VALIDATION_ERROR", message)


def json_object(required: set[str], allowed: set[str]):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        bad_request("A JSON object is required")
    if set(data) - allowed:
        bad_request("Unexpected request fields")
    if not required.issubset(data):
        bad_request("Missing required request fields")
    return data


def current_user():
    try:
        user_id = int(get_jwt_identity())
    except (TypeError, ValueError):
        raise ApiError(401, "UNAUTHORIZED", "Invalid token identity")
    user = repo().find_user_by_id(user_id)
    if user is None:
        raise ApiError(401, "UNAUTHORIZED", "Account not found")
    return user


def admin_only(view):
    @wraps(view)
    @jwt_required()
    def decorated(*args, **kwargs):
        user = current_user()
        if user["role"] != "admin":
            raise ApiError(403, "FORBIDDEN", "Administrator access required")
        return view(*args, **kwargs)
    return decorated


@api.get("/health")
def health():
    return jsonify({"status": "ok"})


@api.post("/api/auth/login")
def login():
    data = json_object({"email", "password"}, {"email", "password"})
    email, password = data["email"], data["password"]
    if not isinstance(email, str) or not isinstance(password, str) or not email.strip() or not password:
        bad_request("A valid email and password are required")
    user = repo().find_user_by_email(email.strip().lower())
    if user is None or not check_password_hash(user["password_hash"], password):
        raise ApiError(401, "UNAUTHORIZED", "Invalid email or password")
    token = create_access_token(identity=str(user["id"]))
    return jsonify({"access_token": token, "role": user["role"]})


def validated_text(data, name, length):
    value = data[name]
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= length:
        bad_request(f"{name.capitalize()} must be 1-{length} nonblank characters")
    return value.strip()


@api.post("/api/tickets")
@jwt_required()
def create_ticket():
    user = current_user()
    if user["role"] != "customer":
        raise ApiError(403, "FORBIDDEN", "Only customers can submit tickets")
    data = json_object({"subject", "description"}, {"subject", "description"})
    subject = validated_text(data, "subject", 200)
    description = validated_text(data, "description", 5000)
    text = f"{subject} {description}"
    try:
        output = current_app.extensions["classifier_service"].predict_category(text)
    except ModelUnavailable as exc:
        raise ApiError(503, "MODEL_UNAVAILABLE", str(exc)) from exc
    category = output["category"]
    if category not in current_app.config["LABELS"]:
        raise ApiError(503, "MODEL_UNAVAILABLE", "Classifier category is invalid")
    ticket = repo().create_ticket(user["id"], subject, description, category, output["model_version"])
    return jsonify({
        "ticket_id": ticket["ticket_id"],
        "predicted_category": ticket["predicted_category"],
        "final_category": ticket["final_category"],
        "status": ticket["status"],
        "model_version": ticket["model_version"],
    }), 201


@api.get("/api/tickets")
@jwt_required()
def list_tickets():
    user = current_user()
    items = repo().list_tickets(user["id"], is_admin=user["role"] == "admin")
    return jsonify({"items": items})


@api.get("/api/tickets/<int:id>")
@jwt_required()
def get_ticket(id):
    user = current_user()
    ticket = repo().get_ticket(id, user["id"], is_admin=user["role"] == "admin")
    if ticket is None:
        raise ApiError(404, "NOT_FOUND", "Ticket not found")
    return jsonify(ticket)


@api.patch("/api/admin/tickets/<int:id>")
@admin_only
def update_ticket(id):
    user = current_user()
    data = json_object(set(), {"status", "final_category"})
    if not data:
        bad_request("At least one field must be provided")
    if "status" in data and (not isinstance(data["status"], str) or data["status"] not in ALLOWED_STATUSES):
        bad_request("Invalid ticket status")
    if "final_category" in data and (not isinstance(data["final_category"], str) or data["final_category"] not in current_app.config["LABELS"]):
        bad_request("Invalid final category")
    ticket = repo().admin_update(id, user["id"], data)
    if ticket is None:
        raise ApiError(404, "NOT_FOUND", "Ticket not found")
    return jsonify(ticket)
