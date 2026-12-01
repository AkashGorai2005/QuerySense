
"""Consistent error shape as the provided OpenAPI contract."""

from flask import jsonify
from werkzeug.exceptions import HTTPException


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status = status
        self.code = code
        self.message = message
        super().__init__(message)


def error_response(status: int, code: str, message: str):
    return jsonify({
        "error": {
            "code": code,
            "message": message
        }
    }), status


def register_errors(app):

    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return error_response(
            error.status,
            error.code,
            error.message
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        code = (
            "NOT_FOUND" if error.code == 404
            else "BAD_REQUEST" if error.code == 400
            else "HTTP_ERROR"
        )

        return error_response(
            error.code or 500,
            code,
            error.description
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.exception("Unhandled application error")

        return error_response(
            500,
            "INTERNAL_SERVER_ERROR",
            "An unexpected server error occurred"
        )
