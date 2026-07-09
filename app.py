"""
app.py
-------
AI Interview Assistant — Flask web application entry point.

Routes:
    /                 -> landing page, set / recall candidate name
    /practice         -> choose category & start a practice session
    /question         -> (POST) fetch a random question for a category
    /submit           -> (POST) submit an answer, run NLP analysis, store + return feedback
    /history           -> performance tracking dashboard
    /api/history       -> JSON performance data (for charting)
"""

import json
import os
import random

from flask import Flask, render_template, request, jsonify, session, redirect, url_for

import database
import nlp_engine

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

QUESTIONS_PATH = os.path.join(os.path.dirname(__file__), "data", "questions.json")
with open(QUESTIONS_PATH, "r") as f:
    QUESTION_BANK = json.load(f)

CATEGORY_LABELS = {
    "python": "Python",
    "sql": "SQL",
    "dsa": "Data Structures & Algorithms",
    "hr": "HR / Behavioral",
}

database.init_db()


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = request.form.get("name", "").strip() or "Guest"
        session["user_name"] = name
        session["user_id"] = database.get_or_create_user(name)
        return redirect(url_for("practice"))
    return render_template("index.html")


@app.route("/practice")
def practice():
    if "user_id" not in session:
        return redirect(url_for("index"))
    return render_template(
        "practice.html",
        categories=CATEGORY_LABELS,
        user_name=session.get("user_name"),
    )


@app.route("/start_session", methods=["POST"])
def start_session():
    if "user_id" not in session:
        return jsonify({"error": "not_logged_in"}), 401
    category = request.json.get("category")
    if category not in QUESTION_BANK:
        return jsonify({"error": "invalid_category"}), 400

    session_id = database.create_session(session["user_id"], category)
    session["session_id"] = session_id
    session["category"] = category
    session["asked_ids"] = []

    question = _pick_question(category, [])
    session["asked_ids"] = [question["id"]]
    return jsonify({"session_id": session_id, "question": _public_question(question)})


@app.route("/next_question", methods=["POST"])
def next_question():
    if "session_id" not in session:
        return jsonify({"error": "no_active_session"}), 400
    category = session.get("category")
    asked = session.get("asked_ids", [])
    question = _pick_question(category, asked)
    if question is None:
        return jsonify({"done": True})
    asked.append(question["id"])
    session["asked_ids"] = asked
    return jsonify({"question": _public_question(question)})


@app.route("/submit", methods=["POST"])
def submit():
    if "session_id" not in session:
        return jsonify({"error": "no_active_session"}), 400

    data = request.json
    question_id = data.get("question_id")
    answer_text = (data.get("answer") or "").strip()
    category = session.get("category")

    question = next((q for q in QUESTION_BANK[category] if q["id"] == question_id), None)
    if question is None:
        return jsonify({"error": "invalid_question"}), 400

    if not answer_text:
        return jsonify({"error": "empty_answer"}), 400

    feedback = nlp_engine.generate_feedback(
        question["question"], answer_text, question["model_answer"], question["keywords"]
    )

    database.save_response(
        session["session_id"], question_id, question["question"], answer_text, feedback
    )

    return jsonify({"feedback": feedback})


@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("index"))
    summary = database.get_performance_summary(session["user_id"])
    return render_template("history.html", summary=summary, user_name=session.get("user_name"))


@app.route("/api/history")
def api_history():
    if "user_id" not in session:
        return jsonify({"error": "not_logged_in"}), 401
    return jsonify(database.get_performance_summary(session["user_id"]))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


def _pick_question(category, exclude_ids):
    pool = [q for q in QUESTION_BANK[category] if q["id"] not in exclude_ids]
    if not pool:
        return None
    return random.choice(pool)


def _public_question(question):
    """Strip model_answer/keywords before sending to client (avoid answer leakage)."""
    return {"id": question["id"], "question": question["question"]}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
