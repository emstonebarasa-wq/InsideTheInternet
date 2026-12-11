import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path

_FILE_LOCK = threading.RLock()
_COLLECTIONS = ("users", "lessons", "lesson_progress", "quiz_attempts")

LESSON_SEEDS = (
    {
        "slug": "internet",
        "title": "How the Internet Works",
        "summary": "Discover how connected devices communicate and how information reaches your screen.",
        "content": "The internet is a worldwide network of connected computers and devices. Your device sends a request through a router and network provider. DNS finds the server address for a domain, and the server returns the requested website resources using protocols such as HTTPS.",
        "template_name": "internet.html",
        "image_filename": "internet-background.png",
        "position": 1,
    },
    {
        "slug": "websites",
        "title": "Websites and Web Development",
        "summary": "Learn how browsers, URLs, servers, HTML, CSS and JavaScript work together.",
        "content": "A website is a collection of linked resources served over the internet. A browser requests a URL from a server, DNS resolves the domain, and the browser renders the response. HTML provides structure, CSS appearance, and JavaScript interaction.",
        "template_name": "websites.html",
        "image_filename": "image4.png",
        "position": 2,
    },
    {
        "slug": "servers",
        "title": "Servers and Databases",
        "summary": "Understand where online information is stored and how applications retrieve it.",
        "content": "A server provides resources or services to clients. Databases organize structured information such as profiles and learning progress. Applications validate requests, query a database, and return a response.",
        "template_name": "servers.html",
        "image_filename": "topic-servers.jpg",
        "position": 3,
    },
    {
        "slug": "cybersecurity",
        "title": "Cybersecurity",
        "summary": "Explore digital privacy, security, and ways to protect information online.",
        "content": "Cybersecurity protects digital systems and data. Confidentiality limits who can view information, integrity keeps it accurate, and availability keeps systems usable. Unique passwords, multifactor authentication, updates, and careful link verification help reduce risk.",
        "template_name": "cybersecurity.html",
        "image_filename": "cybersecurity.png",
        "position": 4,
    },
    {
        "slug": "emerging-tech",
        "title": "Emerging Technologies",
        "summary": "Explore artificial intelligence, cloud computing, and connected devices.",
        "content": "Artificial intelligence identifies patterns in data to make predictions or generate content. Cloud computing provides scalable resources over the internet, while Internet of Things devices collect and exchange data.",
        "template_name": "emerging-tech.html",
        "image_filename": "The-rise-of-internet-culture.png.jpg",
        "position": 5,
    },
    {
        "slug": "glossary",
        "title": "Technology Glossary",
        "summary": "Find clear explanations of important terms used across the digital world.",
        "content": "Explore core terms including bandwidth, browser, cloud computing, DNS, domain, encryption, internet, IP address, server, URL, and website.",
        "template_name": "glossary.html",
        "image_filename": "topic-glossary.svg",
        "position": 6,
    },
)

QUIZ_QUESTIONS = (
    {
        "name": "q1",
        "prompt": "What does DNS do?",
        "options": (
            ("translate", "It translates domain names into IP addresses."),
            ("store", "It stores website files."),
            ("secure", "It encrypts every message on the internet."),
        ),
        "answer": "translate",
        "explanation": "DNS translates domain names into IP addresses.",
    },
    {
        "name": "q2",
        "prompt": "What does a web server do?",
        "options": (
            ("provide", "It responds to requests with website resources or data."),
            ("browse", "It displays websites on your screen."),
            ("address", "It turns domain names into IP addresses."),
        ),
        "answer": "provide",
        "explanation": "A web server responds to requests with resources or data.",
    },
    {
        "name": "q3",
        "prompt": "What does HTTPS help protect?",
        "options": (
            ("connection", "The connection between your browser and a website."),
            ("device", "Your device from every possible virus."),
            ("password", "Your passwords from being forgotten."),
        ),
        "answer": "connection",
        "explanation": "HTTPS encrypts data sent between your browser and a website.",
    },
    {
        "name": "q4",
        "prompt": "What is cloud computing?",
        "options": (
            ("services", "Using computing services delivered over a network."),
            ("weather", "Predicting weather with a computer."),
            ("backup", "Saving every file only on your own device."),
        ),
        "answer": "services",
        "explanation": "Cloud computing provides computing resources over a network.",
    },
)


class JsonStore:
    def __init__(self, path):
        self.path = Path(path)

    def initialize(self):
        with _FILE_LOCK:
            changed = not self.path.exists()
            data = self._read() if not changed else {
                "version": 1, **{name: [] for name in _COLLECTIONS}
            }
            slugs = {lesson["slug"] for lesson in data["lessons"]}
            next_id = max((lesson["id"] for lesson in data["lessons"]), default=0) + 1
            for seed in LESSON_SEEDS:
                if seed["slug"] not in slugs:
                    data["lessons"].append({"id": next_id, **seed})
                    slugs.add(seed["slug"])
                    next_id += 1
                    changed = True
            if changed:
                self._write(data)

    def _read(self):
        try:
            with self.path.open(encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as error:
            raise RuntimeError(f"Invalid JSON data file: {self.path}") from error
        except OSError as error:
            raise RuntimeError(f"Could not read JSON data file: {self.path}") from error
        if (
            not isinstance(data, dict)
            or data.get("version") != 1
            or any(not isinstance(data.get(name), list) for name in _COLLECTIONS)
        ):
            raise RuntimeError(f"Unsupported JSON data structure: {self.path}")
        return data

    def _write(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=self.path.parent,
                prefix=f".{self.path.name}.", suffix=".tmp", delete=False,
            ) as file:
                temporary = Path(file.name)
                json.dump(data, file, ensure_ascii=False, indent=2)
                file.write("\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, self.path)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

    @staticmethod
    def _next_id(records):
        return max((record["id"] for record in records), default=0) + 1

    def get_lessons(self):
        with _FILE_LOCK:
            return sorted(self._read()["lessons"], key=lambda item: item["position"])

    def get_lesson(self, slug):
        with _FILE_LOCK:
            return next((row for row in self._read()["lessons"] if row["slug"] == slug), None)

    def get_user_by_id(self, user_id):
        with _FILE_LOCK:
            users = self._read()["users"]
        return next((row for row in users if row["id"] == user_id), None)

    def get_user_by_username(self, username):
        with _FILE_LOCK:
            return next(
                (row for row in self._read()["users"] if row["username"].casefold() == username.casefold()),
                None,
            )

    def create_user(self, username, password_hash):
        with _FILE_LOCK:
            data = self._read()
            if any(row["username"].casefold() == username.casefold() for row in data["users"]):
                return None
            user = {
                "id": self._next_id(data["users"]),
                "username": username,
                "password_hash": password_hash,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            data["users"].append(user)
            self._write(data)
            return user

    def get_lesson_progress(self, user_id):
        with _FILE_LOCK:
            return [row for row in self._read()["lesson_progress"] if row["user_id"] == user_id]

    def is_lesson_completed(self, user_id, lesson_id):
        return any(row["lesson_id"] == lesson_id for row in self.get_lesson_progress(user_id))

    def complete_lesson(self, user_id, lesson_id):
        with _FILE_LOCK:
            data = self._read()
            if any(
                row["user_id"] == user_id and row["lesson_id"] == lesson_id
                for row in data["lesson_progress"]
            ):
                return False
            data["lesson_progress"].append(
                {
                    "id": self._next_id(data["lesson_progress"]),
                    "user_id": user_id,
                    "lesson_id": lesson_id,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            self._write(data)
            return True

    def get_quiz_attempts(self, user_id, limit=None):
        with _FILE_LOCK:
            rows = [row for row in self._read()["quiz_attempts"] if row["user_id"] == user_id]
        rows.sort(key=lambda row: row["completed_at"], reverse=True)
        return rows if limit is None else rows[:limit]

    def add_quiz_attempt(self, user_id, score, total):
        if user_id is None:
            return False
        with _FILE_LOCK:
            data = self._read()
            data["quiz_attempts"].append(
                {
                    "id": self._next_id(data["quiz_attempts"]),
                    "user_id": user_id,
                    "score": score,
                    "total": total,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            self._write(data)
        return True

    def search_lessons(self, query):
        if not query:
            return []
        term = query.casefold()
        return [
            lesson
            for lesson in self.get_lessons()
            if any(term in lesson[key].casefold() for key in ("title", "summary", "content"))
        ][:6]
