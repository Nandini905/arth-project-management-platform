"""Exercise the actual API through Nginx against a disposable Compose database."""
import secrets
import json
import time

import httpx
from websockets.sync.client import connect


def main():
    with httpx.Client(base_url="http://localhost:8080", timeout=15) as client:
        client.get("/").raise_for_status()
        client.get("/openapi.json").raise_for_status()
        accounts = []
        for name in ("Owner", "Member"):
            email = f"ci-{secrets.token_hex(8)}@example.com"
            password = "CiPassword" + secrets.token_hex(12)
            response = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
            response.raise_for_status()
            user = response.json()["data"]
            response = client.post("/api/auth/login", json={"email": email, "password": password})
            response.raise_for_status()
            accounts.append((user, {"Authorization": "Bearer " + response.json()["data"]["access_token"]}))
        owner, owner_headers = accounts[0]
        member, member_headers = accounts[1]
        with connect("ws://localhost:8080/api/live", origin="http://localhost:8080") as socket:
            socket.send(owner_headers["Authorization"].split(" ", 1)[1])
            assert json.loads(socket.recv(timeout=8))["type"] == "ready"
            response = client.post("/api/projects", headers=owner_headers, json={"name": "CI project"})
            response.raise_for_status()
            assert json.loads(socket.recv(timeout=8))["type"] == "workspace.updated"
        response.raise_for_status()
        pid = response.json()["data"]["id"]
        client.post(f"/api/projects/{pid}/members", headers=owner_headers, json={"email": member["email"]}).raise_for_status()
        response = client.post(f"/api/projects/{pid}/tasks", headers=member_headers, json={
            "title": "CI task", "description": "Test PostgreSQL persistence",
            "assignee_id": member["id"], "due_date": "2027-05-01",
        })
        response.raise_for_status()
        tid = response.json()["data"]["id"]
        attachment = client.post(f"/api/tasks/{tid}/attachments", headers=member_headers,
                                 files={"file": ("ci.txt", b"Persistent test attachment", "text/plain")})
        attachment.raise_for_status()
        aid = attachment.json()["data"]["id"]
        assert client.get(f"/api/tasks/{tid}/attachments/{aid}/download", headers=owner_headers).content == b"Persistent test attachment"
        assert client.patch(f"/api/tasks/{tid}", headers=owner_headers, json={"status": "Completed"}).status_code == 403
        client.patch(f"/api/tasks/{tid}", headers=member_headers, json={"status": "Completed"}).raise_for_status()
        stats = client.get("/api/dashboard/stats", headers=member_headers)
        stats.raise_for_status()
        assert stats.json()["data"]["completed_tasks"] == 1
        assert client.get("/api/dashboard/stats", headers=member_headers).json() == stats.json()
        events = client.get(f"/api/projects/{pid}/activity", headers=member_headers)
        events.raise_for_status()
        assert any(event["action"] == "attachment.added" for event in events.json()["data"]["items"])
        for _ in range(20):
            messages = httpx.get("http://localhost:8025/api/v1/messages", timeout=5)
            messages.raise_for_status()
            if any(message["Subject"] == "Task assigned" for message in messages.json()["messages"]):
                break
            time.sleep(1)
        else:
            raise AssertionError("Email worker did not deliver the task notification to Mailpit")
        client.delete(f"/api/projects/{pid}/members/{member['id']}", headers=owner_headers).raise_for_status()
        assert client.get(f"/api/tasks/{tid}", headers=owner_headers).json()["data"]["assignee_id"] is None
        assert client.get("/api/dashboard/stats", headers=member_headers).json()["data"]["total_tasks"] == 0
        client.delete(f"/api/projects/{pid}", headers=owner_headers).raise_for_status()
        client.post("/api/auth/logout", headers=member_headers).raise_for_status()
        assert client.get("/api/auth/me", headers=member_headers).status_code == 401
        print("PostgreSQL and Nginx smoke workflow passed.")


if __name__ == "__main__":
    main()
