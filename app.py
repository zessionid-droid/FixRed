
from flask import Flask, render_template, jsonify
import sqlite3
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static")
)

DB_PATH = os.environ.get(
    "DB_PATH",
    os.path.join(BASE_DIR, "database.db")
)


def init_db():
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL,
                duration INTEGER NOT NULL,
                started_at REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({
        "status": "online",
        "application": "FIXMERAH",
        "version": "2.0"
    })


@app.errorhandler(404)
def page_not_found(error):
    return jsonify({
        "success": False,
        "error": "404 Not Found",
        "message": "Halaman tidak ditemukan."
    }), 404


init_db()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
