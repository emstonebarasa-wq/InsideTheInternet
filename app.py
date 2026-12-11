import hmac
import os
import re
import secrets
from datetime import datetime
from functools import wraps
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from learning_data import JsonStore, LESSON_SEEDS, QUIZ_QUESTIONS

load_dotenv()


def csrf_token():
    return session.setdefault("_csrf_token", secrets.token_urlsafe(32))


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.current_user is None:
            flash("Please sign in to access your learning progress.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def score_quiz(answers):
    if not isinstance(answers, dict):
        return None
    score, feedback = 0, {}
    for question in QUIZ_QUESTIONS:
        selected = answers.get(question["name"])
        if not isinstance(selected, str) or selected not in {value for value, _ in question["options"]}:
            return None
        correct = selected == question["answer"]
        score += correct
        feedback[question["name"]] = (
            f"{'Correct!' if correct else 'Not quite.'} {question['explanation']}"
        )
    return score, feedback


def create_app(test_config=None):
    app = Flask(__name__, template_folder="templates", static_folder="images", static_url_path="/images")
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        JSON_DATABASE_PATH=Path(app.instance_path) / "inside_the_internet.json",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "").lower() in {"1", "true", "yes"},
    )
    if test_config:
        app.config.update(test_config)
    store = JsonStore(app.config["JSON_DATABASE_PATH"])
    store.initialize()
    app.extensions["json_store"] = store

    @app.before_request
    def load_user_and_check_csrf():
        user_id = session.get("user_id")
        g.current_user = store.get_user_by_id(user_id) if user_id else None
        if request.method == "POST":
            supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token")
            expected = session.get("_csrf_token", "")
            if not supplied or not expected or not hmac.compare_digest(supplied, expected):
                if request.path.startswith("/api/"):
                    return jsonify(error="The form session expired. Refresh and try again."), 400
                abort(400, description="The form session expired. Refresh and try again.")

    @app.context_processor
    def inject_template_values():
        return {"current_user": g.get("current_user"), "csrf_token": csrf_token}

    @app.get("/")
    @app.get("/index.html")
    def home():
        lessons = store.get_lessons()
        completed = len(store.get_lesson_progress(g.current_user["id"])) if g.current_user else 0
        return render_template("index.html", lessons=lessons, completed_count=completed, lesson_count=len(lessons))

    @app.get("/lessons/<slug>")
    def lesson(slug):
        record = store.get_lesson(slug)
        if record is None:
            abort(404)
        completed = g.current_user is not None and store.is_lesson_completed(g.current_user["id"], record["id"])
        return render_template(record["template_name"], lesson=record, is_completed=completed)

    @app.get("/<slug>.html")
    def legacy_page(slug):
        if slug == "index":
            return redirect(url_for("home"))
        if slug == "quiz":
            return redirect(url_for("quiz"))
        if slug == "signin":
            return redirect(url_for("login"))
        record = store.get_lesson(slug)
        if record is None:
            abort(404)
        return redirect(url_for("lesson", slug=record["slug"]))

    @app.get("/search")
    def search():
        query = request.args.get("q", "").strip()[:100]
        return render_template("search.html", query=query, results=store.search_lessons(query))

    @app.get("/api/search")
    def search_api():
        query = request.args.get("q", "").strip()[:100]
        results = store.search_lessons(query)
        return jsonify(results=[
            {"title": row["title"], "summary": row["summary"], "url": url_for("lesson", slug=row["slug"])}
            for row in results
        ])

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.current_user is not None:
            return redirect(url_for("home"))
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            password = request.form.get("password", "")
            confirmation = request.form.get("confirm_password", "")
            if not re.fullmatch(r"[a-z0-9_]{3,32}", username):
                flash("Use a username with 3–32 letters, numbers, or underscores.", "error")
            elif not 8 <= len(password) <= 128:
                flash("Your password must be between 8 and 128 characters.", "error")
            elif password != confirmation:
                flash("The passwords do not match.", "error")
            elif store.get_user_by_username(username) is not None:
                flash("That username is already in use.", "error")
            else:
                user = store.create_user(username, generate_password_hash(password))
                if user is None:
                    flash("That username is already in use.", "error")
                else:
                    session.clear()
                    session["user_id"] = user["id"]
                    flash("Your account is ready. Start exploring!", "success")
                    return redirect(url_for("home"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.current_user is not None:
            return redirect(url_for("home"))
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            user = store.get_user_by_username(username)
            if user is None or not check_password_hash(user["password_hash"], request.form.get("password", "")):
                flash("Invalid username or password.", "error")
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash(f"Welcome back, {user['username']}!", "success")
                return redirect(url_for("home"))
        return render_template("signin.html")

    @app.post("/logout")
    def logout():
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("home"))

    @app.get("/progress")
    @login_required
    def progress():
        user_id = g.current_user["id"]
        completed = {row["lesson_id"]: row["completed_at"] for row in store.get_lesson_progress(user_id)}
        attempts = store.get_quiz_attempts(user_id, limit=10)
        for attempt in attempts:
            attempt["completed_at"] = datetime.fromisoformat(attempt["completed_at"])
        return render_template(
            "progress.html", lessons=store.get_lessons(), completed=completed,
            attempts=attempts, completed_count=len(completed),
        )

    @app.post("/lessons/<slug>/complete")
    @login_required
    def complete_lesson(slug):
        record = store.get_lesson(slug)
        if record is None:
            abort(404)
        marked = store.complete_lesson(g.current_user["id"], record["id"])
        flash("Lesson marked complete." if marked else "You have already completed this lesson.", "success")
        return redirect(url_for("lesson", slug=record["slug"]))

    def save_quiz_attempt(score):
        return store.add_quiz_attempt(
            g.current_user["id"] if g.current_user else None, score, len(QUIZ_QUESTIONS)
        )

    def render_quiz_page(result=None, feedback=None, saved=False, status=200):
        public_questions = [
            {key: question[key] for key in ("name", "prompt", "options")}
            for question in QUIZ_QUESTIONS
        ]
        attempts = store.get_quiz_attempts(g.current_user["id"], limit=5) if g.current_user else []
        return render_template(
            "quiz.html", questions=public_questions, lessons=store.get_lessons(),
            result=result, feedback=feedback or {}, saved=saved, attempts=attempts,
        ), status

    @app.route("/quiz", methods=["GET", "POST"])
    def quiz():
        if request.method == "POST":
            scored = score_quiz(request.form.to_dict())
            if scored is None:
                flash("Please answer every question before submitting.", "error")
                return render_quiz_page(status=400)
            score, feedback = scored
            return render_quiz_page(
                result={"score": score, "total": len(QUIZ_QUESTIONS)},
                feedback=feedback, saved=save_quiz_attempt(score),
            )
        return render_quiz_page()

    @app.post("/api/quiz/submit")
    def submit_quiz():
        payload = request.get_json(silent=True) or {}
        scored = score_quiz(payload.get("answers")) if isinstance(payload, dict) else None
        if scored is None:
            return jsonify(error="Please answer every question before submitting."), 400
        score, feedback = scored
        return jsonify(
            score=score, total=len(QUIZ_QUESTIONS), feedback=feedback,
            saved=save_quiz_attempt(score),
        )

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
