# AI Interview Assistant 🎯

An AI-powered interview preparation platform that helps candidates practice
technical and HR interviews through automated question generation, NLP-based
response analysis, feedback generation, and performance tracking.

Built with **Python, Flask, SQL (SQLite), and NLP** (TF-IDF / cosine
similarity implemented from first principles).

---

## ✨ Features

- **Automated question generation** — pulls from a curated bank across
  Python, SQL, Data Structures & Algorithms, and HR/Behavioral tracks, served
  one at a time without repeats within a session.
- **NLP response analysis** — every answer is scored using:
  - TF-IDF vectorization + cosine similarity against a model answer (semantic relevance)
  - Keyword / concept coverage detection
  - Filler-word & hedging-language detection ("um", "like", "I guess"...)
  - Structure heuristics (answer length, sentence count)
- **Automated feedback generation** — a rule-based feedback engine turns the
  analysis into a weighted overall score (0–100), a qualitative verdict, and
  actionable, human-readable tips.
- **Performance tracking** — every response is persisted to a SQL database;
  a dashboard shows average score, score-by-category breakdown, and a
  history of recent answers.

## 🏗️ Architecture

```
ai-interview-assistant/
├── app.py              # Flask routes / application entry point
├── nlp_engine.py        # TF-IDF vectorizer, cosine similarity, scoring, feedback generation
├── database.py           # SQLite schema + persistence layer
├── data/questions.json   # Question bank (question, model answer, keywords)
├── templates/            # Jinja2 HTML templates
├── static/                # CSS + vanilla JS front end
├── requirements.txt
├── Procfile               # for Render / Heroku-style deployment
└── runtime.txt
```

**Why hand-rolled NLP instead of a library?** The TF-IDF + cosine similarity
engine in `nlp_engine.py` is implemented from scratch with plain Python and
NumPy so the project has zero heavyweight ML dependencies (no scikit-learn,
no model downloads) while still demonstrating real information-retrieval /
NLP concepts end-to-end — good both for fast, free-tier deployment and for
explaining exactly how the scoring works in an interview about *this*
project.

## 🖥️ Run locally

```bash
git clone <your-repo-url>
cd ai-interview-assistant
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
python app.py
```

Visit `http://127.0.0.1:5000`. The SQLite database (`interview_data.db`) is
created automatically on first run.

## ☁️ Deploy it live (free options)

Any of these give you a public URL to put on your resume/portfolio in
minutes. Pick one:

### Option A — Render.com (recommended, easiest)
1. Push this folder to a new GitHub repo.
2. Go to [render.com](https://render.com) → **New +** → **Web Service** → connect your repo.
3. Settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
4. Add an environment variable `SECRET_KEY` with any random string.
5. Click **Create Web Service**. Render will give you a live URL like
   `https://ai-interview-assistant.onrender.com`.

### Option B — Railway.app
1. Push to GitHub, then on [railway.app](https://railway.app) choose
   **New Project → Deploy from GitHub repo**.
2. Railway auto-detects the `Procfile`. Add the `SECRET_KEY` env var under
   **Variables**.
3. Deploy — Railway gives you a public `*.up.railway.app` URL.

### Option C — PythonAnywhere (simple, Flask-friendly)
1. Upload the project files (or `git clone` from the PythonAnywhere Bash console).
2. Create a new **Web App** → Flask → point the WSGI file to `app.py`'s `app` object.
3. Install requirements in a virtualenv via the PythonAnywhere console:
   `pip install -r requirements.txt`
4. Reload the web app — it's live at `yourusername.pythonanywhere.com`.

> All three have free tiers suitable for a portfolio demo. Render/Railway
> need a GitHub repo; PythonAnywhere lets you upload files directly.

## 📄 Resume bullet points (matches this project)

- Developed an AI-based interview preparation platform to help candidates
  practice technical and HR interviews through automated question generation.
- Implemented response analysis, feedback generation, and performance
  tracking features using a custom TF-IDF/cosine-similarity NLP pipeline to
  improve interview preparation.
- Designed a user-focused workflow (Flask + SQLite) for interview practice
  and personalized, data-driven feedback.
- **Technologies:** Python, SQL, Natural Language Processing (NLP), Flask,
  HTML/CSS/JS

## 🔮 Possible extensions

- Swap the hand-rolled TF-IDF for sentence-transformer embeddings for deeper
  semantic scoring.
- Add speech-to-text so candidates can practice answering out loud.
- Add an admin view to expand the question bank via a form instead of
  editing JSON directly.
- Add auth (proper login) instead of the current lightweight name-based
  session.
