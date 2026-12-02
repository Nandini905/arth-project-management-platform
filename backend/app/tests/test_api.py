from datetime import datetime, timedelta, timezone

import jwt
from app.core.config import get_settings


def request(client, method, path, expected, token=None, body=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = client.request(method, "/api" + path, headers=headers, json=body)
    assert response.status_code == expected, response.text
    return response.json()["data"] if response.content and expected < 400 else None


def account(client, name):
    credentials = {"email": f"{name}@example.com", "password": "Password123"}
    user = request(client, "POST", "/auth/register", 201, body={**credentials, "name": name})
    login = request(client, "POST", "/auth/login", 200, body=credentials)
    return user, login["access_token"]


def test_auth(client):
    user, token = account(client, "Ada")
    request(client, "POST", "/auth/register", 409, body={"name": "Other", "email": user["email"], "password": "Password123"})
    request(client, "POST", "/auth/login", 401, body={"email": user["email"], "password": "Wrong"})
    request(client, "GET", "/auth/me", 401)
    request(client, "GET", "/auth/me", 401, "invalid")
    now = datetime.now(timezone.utc)
    expired = jwt.encode({"sub": str(user["id"]), "iat": now-timedelta(hours=2), "exp": now-timedelta(hours=1)},
                         get_settings().secret_key.get_secret_value(), algorithm="HS256")
    request(client, "GET", "/auth/me", 401, expired)
    assert request(client, "GET", "/auth/me", 200, token)["id"] == user["id"]
    request(client, "POST", "/auth/logout", 200, token)
    assert client.get("/openapi.json").status_code == 200


def test_project_task_workflow(client):
    owner, a = account(client, "Ada")
    member, b = account(client, "Ben")
    outsider, c = account(client, "Cora")
    project = request(client, "POST", "/projects", 201, a, {"name": "Launch"})
    path = f"/projects/{project['id']}"
    request(client, "GET", path, 403, c)
    request(client, "POST", path+"/tasks", 403, c, {"title": "Denied"})
    request(client, "POST", path+"/members", 201, a, {"email": member["email"]})
    request(client, "POST", path+"/members", 409, a, {"user_id": member["id"]})
    request(client, "POST", path+"/members", 403, b, {"email": outsider["email"]})
    request(client, "DELETE", path+f"/members/{owner['id']}", 403, a)
    request(client, "PUT", path, 403, b, {"name": "Denied"})
    request(client, "DELETE", path, 403, b)
    request(client, "PUT", path, 200, a, {"name": "Release"})
    request(client, "POST", path+"/tasks", 422, b, {"title": "No", "assignee_id": outsider["id"]})
    task = request(client, "POST", path+"/tasks", 201, b, {"title": "Review launch", "priority": "High"})
    item = f"/tasks/{task['id']}"
    request(client, "GET", item, 403, c)
    request(client, "PATCH", item, 403, a, {"title": "Denied"})
    request(client, "DELETE", item, 403, b)
    request(client, "PATCH", item, 403, b, {"status": "Completed"})
    request(client, "PATCH", item, 403, b, {"status": "Completed", "assignee_id": owner["id"], "description": "Review"})
    request(client, "PATCH", item, 200, b, {"assignee_id": owner["id"], "description": "Review", "due_date": "2027-02-15"})
    request(client, "PATCH", item, 200, a, {"status": "In Progress"})
    request(client, "DELETE", item, 403, a)
    request(client, "PATCH", item, 200, a, {"status": "Completed"})
    assert request(client, "GET", "/dashboard/stats", 200, b)["completed_tasks"] == 1
    assert request(client, "GET", "/dashboard/stats", 200, c)["total_tasks"] == 0
    request(client, "PATCH", item, 200, a, {"status": "Todo", "assignee_id": member["id"]})
    result = request(client, "GET", "/tasks?search=launch&priority=High&status=Todo&page=1&limit=1", 200, b)
    assert result["total"] == 1
    assert request(client, "GET", "/tasks?search=launch", 200, c)["total"] == 0
    request(client, "DELETE", path+f"/members/{member['id']}", 204, a)
    assert request(client, "GET", item, 200, a)["assignee_id"] is None
    request(client, "GET", item, 403, b)
    request(client, "DELETE", item, 204, a)
    request(client, "DELETE", path, 204, a)
    request(client, "GET", path, 404, a)


def test_pagination(client):
    _, token = account(client, "Ada")
    project = request(client, "POST", "/projects", 201, token, {"name": "Search"})
    for index in range(3):
        request(client, "POST", f"/projects/{project['id']}/tasks", 201, token, {"title": f"Match {index}"})
    first = request(client, "GET", "/tasks?search=match&limit=2", 200, token)
    second = request(client, "GET", "/tasks?search=match&limit=2&page=2", 200, token)
    assert first["total_pages"] == 2 and len(second["items"]) == 1
    assert second["items"][0]["id"] not in [x["id"] for x in first["items"]]
    request(client, "GET", "/tasks?page=0", 422, token)
