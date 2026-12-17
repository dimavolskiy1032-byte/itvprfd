import os
import secrets
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ["TASKFLOW_DB"] = "sqlite:///:memory:"
from app import app, db
from models import Comment, User
from sqlalchemy import text


@app.get("/debug/error")
def simulate_error():
    raise RuntimeError("test only")


class API(unittest.TestCase):
    def setUp(self):
        self.context = app.app_context()
        self.context.push()
        self.addCleanup(self.context.pop)
        self.client = app.test_client()

    def check(self, method, url, status, body=None):
        response = self.client.open(url, method=method, json=body)
        print(method, url, response.status)
        self.assertEqual(response.status_code, status)
        if status == 204:
            self.assertEqual(response.data, b"")
            return
        self.assertTrue(response.is_json)
        self.assertNotIn(b"password", response.data)
        return response.json

    def test_crud(self):
        self.check("POST", "/projects", 400, {})
        p = self.check("POST", "/projects", 201, {"name": "Учебный"})["id"]
        self.check("POST", "/projects", 409, {"name": "Учебный"})
        self.check("GET", "/projects/999/tasks", 404)
        for bad in [[], {"title": " "}, {"title": "x", "project_id": 999}, {"title": "x", "status": []}]:
            self.check("POST", "/tasks", 400, bad)
        task = self.check("POST", "/tasks", 201, {"title": " Тест ", "project_id": p})
        url = "/tasks/" + str(task["id"])
        self.assertEqual(task["title"], "Тест")
        self.assertEqual(self.check("GET", "/tasks", 200), [task])
        self.assertEqual(self.check("GET", f"/projects/{p}/tasks", 200), [task])
        db.session.execute(text("UPDATE tasks SET updated_at='2001-01-01 00:00:00'"))
        db.session.commit()
        self.check("PUT", url, 400, {"status": "bad"})
        self.check("PUT", url, 200, {"status": "done"})
        self.assertEqual(self.check("GET", url, 200)["status"], "done")
        self.assertFalse(db.session.scalar(text("SELECT updated_at FROM tasks")).startswith("2001"))
        self.check("POST", url + "/comments", 400, {"text": " "})
        comment = self.check("POST", url + "/comments", 201, {"text": "Готово"})
        self.assertEqual(self.check("GET", url + "/comments", 200), [comment])
        self.check("DELETE", url, 204)
        self.assertEqual(Comment.query.count(), 0)
        self.check("GET", url, 404)
        self.check("GET", url + "/comments", 404)
        self.check("DELETE", url, 404)

    def test_auth(self):
        user = dict(username="student", password=secrets.token_hex(10), email="test@example.org")
        self.check("POST", "/auth/register", 400, {})
        self.check("POST", "/auth/register", 400, dict(user, password="short"))
        self.check("POST", "/auth/register", 201, user)
        self.assertTrue(User.query.one().password_hash.startswith("$2"))
        self.check("POST", "/auth/register", 409, user)
        self.check("POST", "/auth/login", 200, user)
        a = self.check("POST", "/auth/login", 401, dict(user, password="wrong!"))
        b = self.check("POST", "/auth/login", 401, dict(user, email="unknown@example.org"))
        self.assertEqual(a, b)

    def test_errors(self):
        self.check("GET", "/missing", 404)
        self.check("GET", "/debug/error", 500)
