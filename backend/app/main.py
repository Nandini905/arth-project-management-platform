from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import get_settings
from app.core.exceptions import register_handlers
from app.core.logging import configure_logging
from app.core.responses import success
from app.database.connection import get_db

from app.routers import activity, attachments, auth, dashboard, live, members, projects, tasks

app = FastAPI(title="ARTH Project Management Platform")
settings = get_settings()
configure_logging(settings.log_level)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_allowed_origins,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type"])
register_handlers(app)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(members.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(activity.router)
app.include_router(activity.audit_router)
app.include_router(attachments.router)
app.include_router(live.router)


@app.get("/api/health", tags=["Health"])
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1 FROM projects LIMIT 1"))
    return success({"status": "ready"})
