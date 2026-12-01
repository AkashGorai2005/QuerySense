
from flask import current_app

from app import create_app


def test_unexpected_error_returns_safe_json():
    app = create_app(
        test_config={
            "TESTING": True,
            "PROPAGATE_EXCEPTIONS": False,
            "STORAGE_BACKEND": "memory",
        }
    )

    # Temporary route used only for this test.
    @app.get("/test-internal-error")
    def trigger_error():
        raise RuntimeError("PRIVATE_INTERNAL_ERROR_DETAILS")

    client = app.test_client()

    response = client.get("/test-internal-error")

    assert response.status_code == 500

    assert response.get_json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected server error occurred",
        }
    }

    assert b"PRIVATE_INTERNAL_ERROR_DETAILS" not in response.data
