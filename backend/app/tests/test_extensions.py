from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database import connection
from app.models import AuditEvent, EmailJob
from app.services import worker
from app.tests.test_api import account, request


def test_refresh_rotation_and_logout(client):
    user, _ = account(client, "Ada")
    session = request(client, "POST", "/auth/login", 200, body={"email": user["email"], "password": "Password123"})
    rotated = request(client, "POST", "/auth/refresh", 200, body={"refresh_token": session["refresh_token"]})
    assert rotated["refresh_token"] != session["refresh_token"]
    request(client, "POST", "/auth/refresh", 401, body={"refresh_token": session["refresh_token"]})
    request(client, "GET", "/auth/me", 200, rotated["access_token"])
    request(client, "POST", "/auth/logout", 200, rotated["access_token"])
    request(client, "GET", "/auth/me", 401, rotated["access_token"])
    request(client, "POST", "/auth/refresh", 401, body={"refresh_token": rotated["refresh_token"]})


def test_attachments_activity_completion_and_worker(client, monkeypatch):
    owner, a = account(client, "Ada")
    member, b = account(client, "Ben")
    _, outsider = account(client, "Cora")
    project = request(client, "POST", "/projects", 201, a, {"name": "Extensions"})
    pid = project["id"]
    request(client, "POST", f"/projects/{pid}/members", 201, a, {"user_id": member["id"]})
    task = request(client, "POST", f"/projects/{pid}/tasks", 201, b, {
        "title": "Review", "description": "Review copy", "due_date": "2027-03-01", "assignee_id": member["id"]})
    item = f"/tasks/{task['id']}"
    path = "/api" + item + "/attachments"
    headers = {"Authorization": "Bearer " + b}
    response = client.post(path, headers=headers, files={"file": ("notes.txt", b"review notes", "text/plain")})
    assert response.status_code == 201, response.text
    aid = response.json()["data"]["id"]
    assert request(client, "GET", item+"/attachments", 200, a)[0]["filename"] == "notes.txt"
    response = client.get(path+f"/{aid}/download", headers={"Authorization": "Bearer " + a})
    assert response.content == b"review notes"
    request(client, "GET", item+"/attachments", 403, outsider)
    request(client, "DELETE", item+f"/attachments/{aid}", 403, a)
    request(client, "DELETE", item+f"/attachments/{aid}", 204, b)
    request(client, "PATCH", item, 200, b, {"status": "Completed"})
    request(client, "PATCH", item, 403, b, {"description": ""})
    activity = request(client, "GET", f"/projects/{pid}/activity", 200, a)["items"]
    assert {"task.created", "task.updated", "attachment.added", "attachment.deleted"} <= {event["action"] for event in activity}
    request(client, "GET", f"/projects/{pid}/activity", 403, outsider)
    request(client, "DELETE", f"/projects/{pid}/members/{member['id']}", 204, a)
    assert request(client, "GET", item, 200, a)["status"] == "Todo"
    request(client, "GET", f"/projects/{pid}/activity", 403, b)
    deliveries = []
    monkeypatch.setattr(worker, "send_email", lambda job, settings: deliveries.append(job.subject))
    with Session(connection.get_engine()) as db:
        while worker.process_one(db, get_settings()):
            pass
        assert len(deliveries) >= 3
        assert all(job.state == "sent" for job in db.scalars(select(EmailJob)))
        assert db.scalar(select(AuditEvent).where(AuditEvent.action == "member.removed"))


def test_live_update_and_scope(client):
    _, token = account(client, "Ada")
    with client.websocket_connect("/api/live") as socket:
        socket.send_text(token)
        assert socket.receive_json() == {"type": "ready"}
        request(client, "POST", "/projects", 201, token, {"name": "Live project"})
        assert socket.receive_json() == {"type": "workspace.updated"}
