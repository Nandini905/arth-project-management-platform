import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from app.authorization.authorization_errors import AuthorizationError

logger = logging.getLogger("app.errors")


def failure(code, message, errors=None, headers=None):
    payload = {"success": False, "message": message}
    if errors:
        payload["errors"] = errors
    return JSONResponse(payload, status_code=code, headers=headers)


def register_handlers(app):
    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return failure(exc.status_code, str(exc.detail), headers=exc.headers)

    @app.exception_handler(AuthorizationError)
    async def authorization_error(request, exc):
        logger.warning("Authorization denied on %s", request.url.path)
        return failure(403, str(exc))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        errors = [{"field": ".".join(map(str, item["loc"])), "message": item["msg"]}
                  for item in exc.errors()]
        return failure(422, "Please check the submitted fields.", errors)

    @app.exception_handler(IntegrityError)
    async def conflict(request, exc):
        logger.warning("Database constraint conflict on %s", request.url.path)
        return failure(409, "The requested record already exists or conflicts with existing data.")

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        logger.error("Unexpected %s on %s", type(exc).__name__, request.url.path)
        return failure(500, "An unexpected server error occurred.")
