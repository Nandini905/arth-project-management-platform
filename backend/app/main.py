import logging
import os

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from . import auth, routes
from .db import database

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("arth")
app = FastAPI(title="ARTH Project Workspace", version="1.0")
app.include_router(auth.router)
app.include_router(routes.router)


@app.exception_handler(HTTPException)
async def failure(request, exc):
    return JSONResponse(
        {"error": exc.detail}, status_code=exc.status_code, headers=exc.headers
    )


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    fields = [
        ".".join(map(str, item["loc"])) + ": " + item["msg"] for item in exc.errors()
    ]
    return JSONResponse(
        {"error": "Check the submitted fields.", "details": fields}, status_code=422
    )


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse(
        {"error": "This record already exists or conflicts with an existing record."},
        status_code=409,
    )


@app.exception_handler(Exception)
async def unexpected(request, exc):
    log.error("Unhandled %s at %s", type(exc).__name__, request.url.path)
    return JSONResponse(
        {"error": "An unexpected server error occurred."}, status_code=500
    )


@app.get("/api/health", tags=["Readiness"])
def ready(db=Depends(database)):
    db.execute(text("SELECT 1 FROM projects LIMIT 1"))
    return {"status": "ready"}
