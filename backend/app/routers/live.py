import asyncio

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.authorization.project_policies import visible_projects
from app.database import connection
from app.models import AuditEvent
from app.routers.auth import authenticate_token
from app.core.config import get_settings

router = APIRouter()


def snapshot(token):
    with Session(connection.get_engine()) as db:
        user, _ = authenticate_token(db, token)
        projects = tuple(db.scalars(visible_projects(user).order_by("project_id")))
        count, last = db.execute(select(func.count(AuditEvent.id), func.max(AuditEvent.id))
                                 .where(AuditEvent.project_id.in_(projects))).one()
        return projects, count, last


@router.websocket("/api/live")
async def live(socket: WebSocket):
    origin = socket.headers.get("origin")
    if origin and origin.split("://", 1)[-1] != socket.headers.get("host") and origin not in get_settings().cors_allowed_origins:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        token = await asyncio.wait_for(socket.receive_text(), timeout=5)
        if len(token) > 4096:
            await socket.close(code=1008)
            return
        previous = await asyncio.to_thread(snapshot, token)
        await socket.send_json({"type": "ready"})
        while True:
            try:
                await asyncio.wait_for(socket.receive_text(), timeout=2)
                await socket.close(code=1008)
                return
            except asyncio.TimeoutError:
                current = await asyncio.to_thread(snapshot, token)
                if current != previous:
                    await socket.send_json({"type": "workspace.updated"})
                    previous = current
    except HTTPException:
        await socket.close(code=1008)
    except asyncio.TimeoutError:
        await socket.close(code=1008)
    except WebSocketDisconnect:
        pass
