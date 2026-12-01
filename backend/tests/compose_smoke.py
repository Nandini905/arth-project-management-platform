"""Explicit smoke test for the disposable CI Compose stack."""

import secrets

import httpx


def main():
    email = "ci-" + secrets.token_hex(8) + "@example.com"
    password = secrets.token_urlsafe(24)
    with httpx.Client(base_url="http://localhost:8080") as client:
        client.get("/").raise_for_status()
        client.get("/openapi.json").raise_for_status()
        client.post(
            "/api/auth/register",
            json=dict(name="CI user", email=email, password=password),
        ).raise_for_status()
        login = client.post(
            "/api/auth/login", json=dict(email=email, password=password)
        )
        login.raise_for_status()
        client.headers["Authorization"] = "Bearer " + login.json()["access_token"]
        project = client.post("/api/projects", json={"name": "CI smoke"})
        project.raise_for_status()
        client.post(
            f"/api/projects/{project.json()['id']}/tasks",
            json={"title": "PostgreSQL smoke"},
        ).raise_for_status()
        stats = client.get("/api/dashboard/stats")
        stats.raise_for_status()
        assert stats.json()["pending_tasks"] == 1
        client.post("/api/auth/logout").raise_for_status()


if __name__ == "__main__":
    main()
