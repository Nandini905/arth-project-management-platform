"""Exercise the actual API through Nginx against a disposable Compose database."""
import secrets

import httpx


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
        response = client.post("/api/projects", headers=owner_headers, json={"name": "CI project"})
        response.raise_for_status()
        pid = response.json()["data"]["id"]
        client.post(f"/api/projects/{pid}/members", headers=owner_headers, json={"email": member["email"]}).raise_for_status()
        response = client.post(f"/api/projects/{pid}/tasks", headers=member_headers, json={
            "title": "CI task", "description": "Test PostgreSQL persistence",
            "assignee_id": member["id"], "due_date": "2027-05-01",
        })
        response.raise_for_status()
        tid = response.json()["data"]["id"]
        assert client.patch(f"/api/tasks/{tid}", headers=owner_headers, json={"status": "Completed"}).status_code == 403
        client.patch(f"/api/tasks/{tid}", headers=member_headers, json={"status": "Completed"}).raise_for_status()
        stats = client.get("/api/dashboard/stats", headers=member_headers)
        stats.raise_for_status()
        assert stats.json()["data"]["completed_tasks"] == 1
        client.delete(f"/api/projects/{pid}/members/{member['id']}", headers=owner_headers).raise_for_status()
        assert client.get(f"/api/tasks/{tid}", headers=owner_headers).json()["data"]["assignee_id"] is None
        client.delete(f"/api/projects/{pid}", headers=owner_headers).raise_for_status()
        client.post("/api/auth/logout", headers=member_headers).raise_for_status()
        print("PostgreSQL and Nginx smoke workflow passed.")


if __name__ == "__main__":
    main()
