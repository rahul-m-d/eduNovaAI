import importlib
import os
import re
import unittest

import app as app_module
from app import DB_PATH, app, get_db_connection


class EduNovaDatabaseInitTests(unittest.TestCase):
    def setUp(self):
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)

    def tearDown(self):
        if os.path.exists(DB_PATH):
            os.remove(DB_PATH)

    def test_get_db_connection_creates_required_tables(self):
        self.assertFalse(os.path.exists(DB_PATH))

        conn = get_db_connection()
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name IN ('users', 'student_profiles')"
        ).fetchall()
        conn.close()

        self.assertGreaterEqual(len(tables), 2)

    def test_register_route_works_when_database_is_missing(self):
        client = app.test_client()

        response = client.post(
            "/api/auth/register",
            json={"username": "alice", "password": "secret123"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["username"], "alice")

    def test_secret_key_uses_environment_variable(self):
        original_value = os.environ.get("EDUNOVA_SECRET_KEY") or os.environ.get("FLASK_SECRET_KEY")
        os.environ["EDUNOVA_SECRET_KEY"] = "env-secret-key"
        try:
            importlib.reload(app_module)
            self.assertEqual(app_module.app.config["SECRET_KEY"], "env-secret-key")
        finally:
            if original_value is None:
                os.environ.pop("EDUNOVA_SECRET_KEY", None)
                os.environ.pop("FLASK_SECRET_KEY", None)
            else:
                os.environ["EDUNOVA_SECRET_KEY"] = original_value
            importlib.reload(app_module)

    def test_home_redirects_to_login_when_not_authenticated(self):
        client = app.test_client()
        response = client.get("/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/login")

    def test_user_profiles_are_isolated_by_user_id(self):
        client = app.test_client()

        client.post("/api/auth/register", json={"username": "userone", "password": "secret123"})
        client.post("/api/auth/register", json={"username": "usertwo", "password": "secret123"})

        client.post("/api/auth/login", json={"username": "userone", "password": "secret123"})
        response_one = client.post(
            "/api/profile",
            json={"education": "B.Sc", "marks": 88, "course": "BCA", "location": "Bangalore", "budget": 200000, "interests": "technology"},
        )
        self.assertEqual(response_one.status_code, 200)

        client.post("/api/auth/logout", json={})
        client.post("/api/auth/login", json={"username": "usertwo", "password": "secret123"})
        response_two = client.post(
            "/api/profile",
            json={"education": "B.Com", "marks": 92, "course": "BBA", "location": "Pune", "budget": 150000, "interests": "business"},
        )
        self.assertEqual(response_two.status_code, 200)

        client.post("/api/auth/logout", json={})
        client.post("/api/auth/login", json={"username": "userone", "password": "secret123"})
        profile_one = client.get("/api/profile")
        self.assertEqual(profile_one.status_code, 200)
        self.assertEqual(profile_one.get_json()["profile"]["course"], "BCA")

    def test_login_and_register_templates_do_not_duplicate_auth_scripts(self):
        for template_name in ["login.html", "register.html"]:
            with open(os.path.join(app_module.BASE_DIR, "templates", template_name), "r", encoding="utf-8") as file:
                html = file.read()
            script_count = len(re.findall(r"<script", html, flags=re.IGNORECASE))
            self.assertEqual(script_count, 1, f"{template_name} should load only the shared app script once.")

    def test_index_template_contains_student_profile_ui(self):
        with open(os.path.join(app_module.BASE_DIR, "templates", "index.html"), "r", encoding="utf-8") as file:
            html = file.read()
        self.assertIn('id="student-profile-form"', html)
        self.assertIn('id="student-score-badge"', html)
        self.assertIn('id="profile-status"', html)


if __name__ == "__main__":
    unittest.main()
