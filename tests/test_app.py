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

    def test_home_loads_without_login(self):
        client = app.test_client()
        response = client.get("/", follow_redirects=False)
        self.assertEqual(response.status_code, 200)
        self.assertIn("EduNova AI", response.get_data(as_text=True))

    def test_college_query_returns_real_results(self):
        client = app.test_client()
        response = client.get("/api/assistant?q=Bangalore%20college")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("results", payload)
        self.assertGreater(len(payload["results"]), 0)
        self.assertNotIn("Try creating your Student Profile first", payload["answer"])

    def test_scholarship_query_returns_real_results(self):
        client = app.test_client()
        response = client.get("/api/assistant?q=scholarship%20for%20students")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("results", payload)
        self.assertGreater(len(payload["results"]), 0)

    def test_exam_query_returns_real_results(self):
        client = app.test_client()
        response = client.get("/api/assistant?q=JEE%20Main%20exam")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("results", payload)
        self.assertGreater(len(payload["results"]), 0)

    def test_scheme_query_returns_real_results(self):
        client = app.test_client()
        response = client.get("/api/assistant?q=government%20scheme%20for%20students")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertIn("results", payload)
        self.assertGreater(len(payload["results"]), 0)

    def test_assistant_understands_funding_paraphrase(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "I need financial help to pay university tuition"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.get_json()["results"]), 0)

    def test_assistant_understands_exam_paraphrase(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "Which test do I take for medical school?"}
        )
        self.assertEqual(response.status_code, 200)
        result_names = [item["name"] for item in response.get_json()["results"]]
        self.assertIn("NEET UG", result_names)
        self.assertEqual(result_names, ["NEET UG"])

    def test_assistant_matches_bengaluru_colleges(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "Recommend a university in Bengaluru"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.get_json()["results"]), 0)

    def test_index_template_has_no_login_form(self):
        with open(os.path.join(app_module.BASE_DIR, "templates", "index.html"), "r", encoding="utf-8") as file:
            html = file.read()
        self.assertNotIn('id="auth-form"', html)
        self.assertNotIn('/login', html)

    def test_index_template_is_chat_only(self):
        with open(os.path.join(app_module.BASE_DIR, "templates", "index.html"), "r", encoding="utf-8") as file:
            html = file.read()
        self.assertIn('id="chat-box"', html)
        self.assertNotIn('id="student-profile-form"', html)
        self.assertNotIn('id="student-score-badge"', html)
        self.assertNotIn('id="profile-status"', html)
        self.assertNotIn('id="assessment-btn"', html)


if __name__ == "__main__":
    unittest.main()
