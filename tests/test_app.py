import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from app import create_app


class CsrfTokenParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.token = None

    def handle_starttag(self, tag, attrs):
        if tag == "input":
            attributes = dict(attrs)
            if attributes.get("name") == "csrf_token":
                self.token = attributes.get("value")


class LearningAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.database_path = Path(self.temp_dir.name) / "learning.json"
        self.config = {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "JSON_DATABASE_PATH": self.database_path,
        }
        self.app = create_app(self.config)
        self.client = self.app.test_client()

    def csrf_token(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        parser = CsrfTokenParser()
        parser.feed(response.get_data(as_text=True))
        self.assertIsNotNone(parser.token)
        return parser.token

    def register(self, username="learner_1"):
        response = self.client.post(
            "/register",
            data={
                "csrf_token": self.csrf_token("/register"),
                "username": username,
                "password": "learning-pass-123",
                "confirm_password": "learning-pass-123",
            },
        )
        self.assertEqual(response.status_code, 302)

    def read_data(self):
        return json.loads(self.database_path.read_text(encoding="utf-8"))

    def quiz_token(self):
        response = self.client.get("/quiz")
        parser = CsrfTokenParser()
        parser.feed(response.get_data(as_text=True))
        return parser.token

    @staticmethod
    def correct_answers():
        return {"q1": "translate", "q2": "provide", "q3": "connection", "q4": "services"}

    def test_registration_hashes_password_and_supports_login(self):
        self.register()
        self.assertEqual(self.client.get("/progress").status_code, 200)
        user = self.read_data()["users"][0]
        self.assertEqual(user["username"], "learner_1")
        self.assertNotEqual(user["password_hash"], "learning-pass-123")
        self.assertTrue(user["password_hash"])

        self.client.post("/logout", data={"csrf_token": self.csrf_token("/progress")})
        response = self.client.post(
            "/login",
            data={
                "csrf_token": self.csrf_token("/login"),
                "username": "LEARNER_1",
                "password": "learning-pass-123",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/progress").status_code, 200)

    def test_search_returns_matching_seeded_lessons(self):
        response = self.client.get("/api/search?q=DNS")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any("Internet" in row["title"] for row in response.get_json()["results"]))
        self.assertEqual(self.client.get("/api/search?q=%20").get_json()["results"], [])
        page = self.client.get("/search?q=DNS")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"How the Internet Works", page.data)

    def test_seeded_lesson_pages_render(self):
        for slug in ("internet", "websites", "servers", "cybersecurity", "emerging-tech", "glossary"):
            with self.subTest(slug=slug):
                response = self.client.get(f"/lessons/{slug}")
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"Track this lesson", response.data)

    def test_existing_topic_urls_redirect_to_dynamic_lesson_pages(self):
        for slug in ("internet", "websites", "servers", "cybersecurity", "emerging-tech", "glossary"):
            with self.subTest(slug=slug):
                response = self.client.get(f"/{slug}.html")
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.headers["Location"], f"/lessons/{slug}")

    def test_authenticated_quiz_attempt_is_scored_and_saved_server_side(self):
        self.register()
        token = self.quiz_token()
        result = self.client.post(
            "/api/quiz/submit",
            json={"answers": self.correct_answers()},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.get_json()["score"], 4)
        self.assertTrue(result.get_json()["saved"])
        invalid_result = self.client.post(
            "/api/quiz/submit",
            json={"answers": {"q1": ["translate"]}},
            headers={"X-CSRF-Token": token},
        )
        self.assertEqual(invalid_result.status_code, 400)
        self.assertEqual(len(self.read_data()["quiz_attempts"]), 1)

    def test_guest_can_take_quiz_without_saving_personal_progress(self):
        result = self.client.post(
            "/api/quiz/submit",
            json={"answers": self.correct_answers()},
            headers={"X-CSRF-Token": self.quiz_token()},
        )
        self.assertEqual(result.status_code, 200)
        self.assertFalse(result.get_json()["saved"])

    def test_lesson_completion_is_idempotent_and_requires_csrf(self):
        self.register()
        path = "/lessons/internet/complete"
        self.assertEqual(self.client.post(path).status_code, 400)
        token = self.csrf_token("/lessons/internet")
        for _ in range(2):
            self.assertEqual(self.client.post(path, data={"csrf_token": token}).status_code, 302)
        self.assertEqual(len(self.read_data()["lesson_progress"]), 1)

    def test_json_data_survives_app_restart_and_is_readable(self):
        self.register()
        raw_data = self.database_path.read_text(encoding="utf-8")
        data = json.loads(raw_data)
        self.assertIn('"users"', raw_data)
        self.assertEqual(len(data["lessons"]), 6)
        self.assertEqual(data["users"][0]["username"], "learner_1")

        restarted = create_app(self.config)
        self.assertEqual(len(restarted.extensions["json_store"].get_lessons()), 6)
        self.assertEqual(restarted.extensions["json_store"].get_user_by_username("learner_1")["id"], 1)

    def test_assets_are_served_from_images(self):
        for path in ("/images/style.css", "/images/internet-background.png", "/images/cybersecurity.png"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                response.close()


if __name__ == "__main__":
    unittest.main()
