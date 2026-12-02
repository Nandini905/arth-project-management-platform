"""Verify data survives a restart of the disposable CI database and API."""
import secrets
import subprocess
import time

import httpx


def main():
    with httpx.Client(base_url="http://localhost:8080", timeout=10) as client:
        email = f"persistence-{secrets.token_hex(8)}@example.com"
        credentials = {"email": email, "password": "TestPassword" + secrets.token_hex(12)}
        client.post("/api/auth/register", json={"name": "Persistence check", **credentials}).raise_for_status()
        response = client.post("/api/auth/login", json=credentials)
        response.raise_for_status()
        client.headers["Authorization"] = "Bearer " + response.json()["data"]["access_token"]
        project = client.post("/api/projects", json={"name": "Restart verification"})
        project.raise_for_status()
        pid = project.json()["data"]["id"]
        task = client.post(f"/api/projects/{pid}/tasks", json={"title": "Data survives restart"})
        task.raise_for_status()
        tid = task.json()["data"]["id"]
        attachment = client.post(f"/api/tasks/{tid}/attachments",
                                 files={"file": ("persist.txt", b"Persistent content", "text/plain")})
        attachment.raise_for_status()
        aid = attachment.json()["data"]["id"]

        subprocess.run(["docker", "compose", "restart", "db"], check=True)
        for _ in range(60):
            ready = subprocess.run(
                ["docker", "compose", "exec", "-T", "db", "pg_isready", "-h", "localhost", "-U", "arth", "-d", "arth"],
                capture_output=True,
            )
            if ready.returncode == 0:
                break
            time.sleep(1)
        else:
            raise AssertionError("PostgreSQL did not recover after the restart.")
        subprocess.run(["docker", "compose", "restart", "backend"], check=True)
        for _ in range(60):
            try:
                if client.get("/api/health").status_code == 200:
                    break
            except httpx.RequestError:
                pass
            time.sleep(1)
        else:
            raise AssertionError("API did not recover after the restart.")

        client.get("/api/auth/me").raise_for_status()
        project = client.get(f"/api/projects/{pid}")
        project.raise_for_status()
        assert project.json()["data"]["name"] == "Restart verification"
        task = client.get(f"/api/tasks/{tid}")
        task.raise_for_status()
        assert task.json()["data"]["title"] == "Data survives restart"
        attachment = client.get(f"/api/tasks/{tid}/attachments/{aid}/download")
        attachment.raise_for_status()
        assert attachment.content == b"Persistent content"
        events = client.get(f"/api/projects/{pid}/activity")
        events.raise_for_status()
        assert any(event["action"] == "attachment.added" for event in events.json()["data"]["items"])
        print("Session, project, task, attachment and audit history survived the restart.")


if __name__ == "__main__":
    main()
