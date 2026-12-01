
"""Flask application factory. Routes depend on repository abstraction, not DB."""
from __future__ import annotations

import os

from dotenv import load_dotenv
from flask import Flask
from flask_jwt_extended import JWTManager

from .errors import register_errors, error_response
from .repositories.memory import MemoryRepository
from .repositories.supabase import SupabaseRepository
from .routes import api
from .services.classifier import ClassifierService

jwt = JWTManager()


def create_app(test_config: dict | None = None, repository=None) -> Flask:
    load_dotenv()

    app = Flask(__name__)

    app.config.update(
        STORAGE_BACKEND=os.getenv("STORAGE_BACKEND", "memory").strip().lower(),
        JWT_SECRET_KEY=os.getenv("JWT_SECRET_KEY", ""),
        CLASSIFIER_MODE=os.getenv("CLASSIFIER_MODE", "mock").lower(),
        CLASSIFIER_PATH=os.getenv(
            "CLASSIFIER_PATH",
            "../model/category_pipeline.joblib"
        ),
        MODEL_VERSION=os.getenv("MODEL_VERSION", "baseline-v1"),
        CATEGORY_LABELS=os.getenv(
            "CATEGORY_LABELS",
            "Billing|Technical Support|Account Management|Product Information|Service Issues"
        ),
        JWT_ACCESS_TOKEN_EXPIRES=3600,
        JWT_ERROR_MESSAGE_KEY="message",
        TESTING=False,
    )

    if test_config:
        app.config.update(test_config)

    # Validate JWT secret
    secret = app.config["JWT_SECRET_KEY"]

    if (
        not isinstance(secret, str)
        or len(secret) < 32
        or secret.startswith("REPLACE_")
    ):
        raise RuntimeError(
            "Set JWT_SECRET_KEY in .env to a random secret of at least 32 characters"
        )

    # Validate category labels
    labels = tuple(
        x.strip()
        for x in app.config["CATEGORY_LABELS"].split("|")
        if x.strip()
    )

    if not labels or len(labels) != len(set(labels)):
        raise RuntimeError(
            "CATEGORY_LABELS must have distinct nonempty labels"
        )

    app.config["LABELS"] = labels

    # Select storage backend
    if repository is not None:
        store = repository

    elif app.config["STORAGE_BACKEND"] == "supabase":
        store = SupabaseRepository(
            os.getenv("DATABASE_URL", "")
        )

    elif app.config["STORAGE_BACKEND"] == "memory":
        store = MemoryRepository()

    else:
        raise RuntimeError(
            "Invalid STORAGE_BACKEND setting. Use 'memory' or 'supabase'."
        )

    # Register storage and classifier
    app.extensions["ticket_repository"] = store

    app.extensions["classifier_service"] = ClassifierService(
        mode=app.config["CLASSIFIER_MODE"],
        path=app.config["CLASSIFIER_PATH"],
        version=app.config["MODEL_VERSION"],
        labels=labels,
    )

    # Initialize JWT
    jwt.init_app(app)

    @jwt.unauthorized_loader
    def missing_jwt(message):
        return error_response(401, "UNAUTHORIZED", message)

    @jwt.invalid_token_loader
    def bad_jwt(message):
        return error_response(
            401,
            "UNAUTHORIZED",
            "Invalid authentication token"
        )

    @jwt.expired_token_loader
    def expired_jwt(header, payload):
        return error_response(
            401,
            "UNAUTHORIZED",
            "Authentication token has expired"
        )

    @jwt.revoked_token_loader
    def revoked_jwt(header, payload):
        return error_response(
            401,
            "UNAUTHORIZED",
            "Authentication token was revoked"
        )

    # Register error handlers and API routes
    register_errors(app)
    app.register_blueprint(api)

    # Seed demo accounts only in temporary memory mode
    if not app.config["TESTING"] and isinstance(store, MemoryRepository):
        _seed_local_demo_accounts(app, store)

    return app


def _seed_local_demo_accounts(app: Flask, repo) -> None:
    """Create local demo accounts only while using memory storage."""
    from werkzeug.security import generate_password_hash

    for role in ("customer", "admin"):
        email = os.getenv(
            f"DEV_{role.upper()}_EMAIL", ""
        ).strip().lower()

        password = os.getenv(
            f"DEV_{role.upper()}_PASSWORD", ""
        )

        if (
            not email
            or not password
            or len(password) < 12
            or password.startswith("SET_")
        ):
            raise RuntimeError(
                f"Set DEV_{role.upper()}_EMAIL and a 12+ character "
                f"DEV_{role.upper()}_PASSWORD in .env"
            )

        if repo.find_user_by_email(email) is None:
            repo.create_user(
                email,
                generate_password_hash(password),
                role
            )
