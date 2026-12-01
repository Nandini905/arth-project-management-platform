import os
import secrets
import unittest
from datetime import datetime, timedelta, timezone

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)

import jwt
from alembic import command
from alembic.config import Config
from app import db
from app.auth import issuer, secret
from app.main import app
from app.policy import allowed
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
        event.listen(
            self.engine,
            "connect",
            lambda connection, _: connection.execute("PRAGMA foreign_keys=ON"),
        )
        self.old_engine = db.engine
        db.engine = self.engine
        command.upgrade(Config("alembic.ini"), "head")

        def test_session():
            with Session(self.engine) as session:
                yield session

        app.dependency_overrides[db.database] = test_session
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        app.dependency_overrides.clear()
        db.engine = self.old_engine
        self.engine.dispose()

    def req(self, method, path, code, user=None, body=None):
        headers = {"Authorization": "Bearer " + user["token"]} if user else {}
        r = self.client.request(method, "/api" + path, headers=headers, json=body)
        self.assertEqual(r.status_code, code, (path, r.text))
        return r.json() if r.content else None

    def account(self, name):
        data = {"email": name + "@example.com", "password": "ten-characters!"}
        user = self.req("POST", "/auth/register", 201, body=dict(data, name=name))
        user["token"] = self.req("POST", "/auth/login", 200, body=data)["access_token"]
        return user

    def test_authentication_and_docs(self):
        a = self.account("Ada")
        self.req(
            "POST",
            "/auth/register",
            409,
            body=dict(name="Other", email="ada@example.com", password="long-password"),
        )
        self.req(
            "POST",
            "/auth/register",
            422,
            body=dict(name="", email="bad", password="short"),
        )
        self.req(
            "POST",
            "/auth/login",
            401,
            body=dict(email="ada@example.com", password="wrong"),
        )
        self.req("GET", "/projects", 401)
        self.req("GET", "/auth/me", 401, {"token": "invalid"})
        expired = jwt.encode(
            dict(
                iss=issuer,
                sub=str(a["id"]),
                iat=datetime.now(timezone.utc) - timedelta(days=2),
                exp=datetime.now(timezone.utc) - timedelta(days=1),
                jti="expired",
            ),
            secret,
            algorithm="HS256",
        )
        self.req("GET", "/auth/me", 401, {"token": expired})
        self.req("GET", "/auth/me", 200, a)
        self.req("POST", "/auth/logout", 204, a)
        self.req("GET", "/auth/me", 401, a)
        for path in ("/docs", "/redoc", "/openapi.json"):
            self.assertEqual(self.client.get(path).status_code, 200)
        self.assertIn("project_members", inspect(self.engine).get_table_names())

    def test_project_task_lifecycle(self):
        a, b, c = (self.account(n) for n in ("Ada", "Ben", "Cora"))
        p = self.req("POST", "/projects", 201, a, {"name": "Launch"})
        base = "/projects/" + str(p["id"])
        self.req("GET", base, 403, b)
        self.req("POST", base + "/tasks", 403, b, {"title": "Outside"})
        self.req("POST", base + "/members", 201, a, {"email": b["email"]})
        self.req("POST", base + "/members", 409, a, {"email": b["email"]})
        self.req("GET", base, 200, b)
        self.req("PUT", base, 403, b, {"name": "Denied"})
        self.req("PUT", base, 200, a, {"name": "Release"})
        self.req("DELETE", base, 403, b)
        self.req("POST", base + "/members", 403, b, {"email": c["email"]})
        self.req("DELETE", base + "/members/" + str(a["id"]), 409, a)
        self.req(
            "POST",
            base + "/tasks",
            422,
            b,
            {"title": "Bad assignee", "assignee_id": c["id"]},
        )
        task = self.req(
            "POST", base + "/tasks", 201, b, {"title": "Publish", "priority": "High"}
        )
        path = "/tasks/" + str(task["id"])
        self.req("GET", path, 403, c)
        self.req("PATCH", path, 403, a, {"title": "Owner override"})
        self.req("DELETE", path, 403, b)
        self.req("PATCH", path, 422, b, {"status": "Completed"})
        self.req("PATCH", path, 422, b, {"status": "Completed", "assignee_id": a["id"]})
        self.req(
            "PATCH",
            path,
            200,
            b,
            {"assignee_id": a["id"], "description": "Release notes"},
        )
        self.req("PATCH", path, 200, a, {"status": "In Progress"})
        self.req("DELETE", path, 403, a)
        self.req("PATCH", path, 200, a, {"status": "Completed"})
        self.req("PATCH", path, 422, a, {"assignee_id": None})
        self.assertEqual(
            self.req("GET", "/dashboard/stats", 200, b)["completed_tasks"], 1
        )
        self.assertEqual(self.req("GET", "/dashboard/stats", 200, c)["total_tasks"], 0)
        self.req("PATCH", path, 200, a, {"status": "Todo", "assignee_id": b["id"]})
        self.req("DELETE", base + "/members/" + str(b["id"]), 409, a)
        self.req("DELETE", path, 204, a)
        self.req("DELETE", base + "/members/" + str(b["id"]), 204, a)
        self.req("GET", base, 403, b)
        self.req("DELETE", base, 204, a)
        self.req("GET", base, 404, a)

    def test_search_pagination_and_visibility(self):
        a, b = self.account("Ada"), self.account("Ben")
        pid = self.req("POST", "/projects", 201, a, {"name": "Search"})["id"]
        for i in range(3):
            self.req(
                "POST",
                f"/projects/{pid}/tasks",
                201,
                a,
                {"title": f"Match {i}", "priority": "High"},
            )
        self.req("POST", f"/projects/{pid}/tasks", 201, a, {"title": "Other"})
        q = f"/tasks?search=match&priority=High&status=Todo&project_id={pid}&limit=2"
        first = self.req("GET", q, 200, a)
        second = self.req("GET", q + "&page=2", 200, a)
        self.assertEqual(
            (first["total"], first["pages"], len(second["items"])), (3, 2, 1)
        )
        self.assertNotIn(second["items"][0]["id"], [t["id"] for t in first["items"]])
        self.assertEqual(self.req("GET", "/tasks?search=match", 200, b)["total"], 0)
        self.req("GET", "/tasks?page=0", 422, a)
        self.req("GET", "/tasks?status=Invalid", 422, a)
        self.req("DELETE", f"/projects/{pid}", 204, a)
        self.assertEqual(self.req("GET", "/tasks", 200, a)["total"], 0)

    def test_default_deny_and_revoked_membership(self):
        resource = {"owner_id": 1}
        for action in (
            "project.view",
            "project.delete",
            "project.update",
            "task.create",
            "task.update",
            "task.delete",
            "unlisted",
        ):
            self.assertFalse(
                allowed(1, action, resource, False, {"creator_id": 1, "status": "Todo"})
            )
        self.assertFalse(allowed(1, "unlisted", resource, True))
