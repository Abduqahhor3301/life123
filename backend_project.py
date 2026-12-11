import os
import sqlite3
from datetime import date
from functools import wraps

from dotenv import load_dotenv
from flask import (Flask, render_template, url_for, request, redirect,
                   session, flash, abort)

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ["SECRET_KEY"]

ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]


TOPICS = [
    ("Life",       "Everyday experience and what I learn from it."),
    ("Philosophy", "Old questions and the thinker who asked them."),
    ("AI",         "Learn to build it, and thinking about what it means."),
    ("Ideas",      "Thoughts that do not fit anywhere else."),
]



# ---------- Database ----------

DB_PATH = os.path.join(app.root_path, "site.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

with get_db() as conn:
    conn.execute("""CREATE TABLE IF NOT EXISTS articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        subheading TEXT,
        topic TEXT,
        date TEXT NOT NULL,
        text TEXT NOT NULL DEFAULT '',
        published INTEGER NOT NULL DEFAULT 1
    )""")
    # Put your four old articles in once, the first time only
    if conn.execute("PRAGMA user_version").fetchone()[0] == 0:
        conn.executemany(
            "INSERT INTO articles (title, date) VALUES (?, ?)",
            [("What am I doing?",          "2026-05-19"),
             ("Seneca's letter to Lucius", "2026-08-01"),
             ("Naval Ravikant",            "2026-08-10"),
             ("Ethical letters to Lucius", "2026-11-24")],
        )
        conn.execute("PRAGMA user_version = 1")

@app.template_filter("dmy")
def dmy(iso):
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"

# ---------- Login ----------

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form["password"] == ADMIN_PASSWORD:
            session["is_admin"] = True
            return redirect(url_for("article_list"))
        flash("Wrong password", "danger")
    return render_template("login.html", title="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# ---------- Public pages ----------

@app.route("/")
@app.route("/home")
def home():
    return render_template("index.html", title="home")

@app.route("/about")
def about():
    return render_template("about.html", title="about")

@app.route("/topic")
def topic():
    rows = get_db().execute(
        "SELECT topic, COUNT(*) AS n FROM articles WHERE published = 1 GROUP BY topic"
    ).fetchall()
    counts = {r["topic"]: r["n"] for r in rows}
    topics = [{"name": name, "description": desc, "count": counts.get(name, 0)}
              for name, desc in TOPICS]
    return render_template("topic.html", title="topic", topics=topics)

@app.route("/topic/<name>")
def topic_articles(name):
    if name not in [n for n, _ in TOPICS]:
        abort(404)
    rows = get_db().execute(
        "SELECT * FROM articles WHERE published = 1 AND topic = ? ORDER BY date DESC, id DESC",
        (name,),
    ).fetchall()
    return render_template("topic_articles.html", title=name, topic=name, articles=rows)

@app.route("/article_list")
def article_list():
    rows = get_db().execute(
        "SELECT * FROM articles WHERE published = 1 ORDER BY date DESC, id DESC"
    ).fetchall()
    return render_template("article_list.html", title="article_list", articles=rows)

@app.route("/article/<int:id>")
def article(id):
    row = get_db().execute(
        "SELECT * FROM articles WHERE id = ? AND published = 1", (id,)
    ).fetchone()
    if row is None:
        abort(404)
    return render_template("article.html", title=row["title"], a=row)

# ---------- Admin ----------

@app.route("/article_backend", methods=["GET", "POST"])
@login_required
def article_backend():
    if request.method == "POST":
        iso = request.form.get("date") or date.today().isoformat()
        with get_db() as conn:
            conn.execute(
                """INSERT INTO articles (title, subheading, topic, date, text, published)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (request.form["title"],
                 request.form.get("subheading"),
                 request.form["topic"],
                 iso,
                 request.form["text"],
                 1 if request.form["action"] == "publish" else 0),
            )
        return redirect(url_for("article_list"))
    return render_template("article_paste_backend.html", title="backend")

@app.route("/delete/<int:id>", methods=["POST"])
@login_required
def delete_article(id):
    with get_db() as conn:
        conn.execute("DELETE FROM articles WHERE id = ?", (id,))
    return redirect(url_for("article_list"))

if __name__ == "__main__":
    app.run(debug=True, port=5002)
  