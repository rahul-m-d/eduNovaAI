import os
import unittest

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


if __name__ == "__main__":
    unittest.main()
