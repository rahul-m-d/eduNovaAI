import os
import unittest
from unittest.mock import patch

import app as app_module
from app import app


class EduNovaAppTests(unittest.TestCase):
    def setUp(self):
        self.llm_patcher = patch.object(app_module, "LLM_ENABLED", False)
        self.llm_patcher.start()
        self.addCleanup(self.llm_patcher.stop)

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

    def test_specific_scholarship_query_returns_title_match_only(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "Imperial College London President's PhD Scholarships"},
        )
        self.assertEqual(response.status_code, 200)
        result_names = [item["name"] for item in response.get_json()["results"]]
        self.assertEqual(result_names, ["Imperial College London President's PhD Scholarships"])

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
        self.assertEqual(result_names[0], "NEET UG")

    def test_assistant_uses_natural_language_responses(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "I need financial help to pay university tuition"}
        )
        self.assertEqual(response.status_code, 200)
        answer = response.get_json()["answer"].lower()
        self.assertTrue("financial" in answer or "money" in answer or "scholarship" in answer)
        self.assertTrue(
            "you" in answer or "your" in answer or "looking for" in answer or "want" in answer
        )

    def test_assistant_greets_naturally_on_hi(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "hi"}
        )
        self.assertEqual(response.status_code, 200)
        answer = response.get_json()["answer"].lower()
        self.assertTrue(
            "hi" in answer or "hello" in answer or "hey" in answer
        )

    def test_assistant_responds_naturally_to_thanks(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "thanks"}
        )
        self.assertEqual(response.status_code, 200)
        answer = response.get_json()["answer"].lower()
        self.assertTrue(
            "welcome" in answer or "happy" in answer or "glad" in answer or "help" in answer
        )

    def test_assistant_greets_naturally_at_night(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "good night"}
        )
        self.assertEqual(response.status_code, 200)
        answer = response.get_json()["answer"].lower()
        self.assertIn("good night", answer)

    def test_assistant_matches_bengaluru_colleges(self):
        client = app.test_client()
        response = client.get(
            "/api/assistant",
            query_string={"q": "Recommend a university in Bengaluru"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.get_json()["results"]), 0)

    def test_search_matches_bangalore_and_bengaluru(self):
        client = app.test_client()
        bangalore = client.get("/api/search", query_string={"q": "Bangalore"})
        bengaluru = client.get("/api/search", query_string={"q": "Bengaluru"})
        self.assertEqual(bangalore.status_code, 200)
        self.assertEqual(bengaluru.status_code, 200)
        self.assertGreater(len(bangalore.get_json()), 0)
        self.assertEqual(
            [item["name"] for item in bangalore.get_json()],
            [item["name"] for item in bengaluru.get_json()],
        )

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
