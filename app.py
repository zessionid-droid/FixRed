
from flask import Flask, render_template, request, jsonify
import sqlite3
import os
import re
import time

app = Flask(__name__)

DB_PATH = os.environ.get("DB_PATH", "database.db")


def connect_db():
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL,
                duration INTEGER NOT NULL,
                started_at REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def mask_number(number):
    return number[:4] + "****" + number[-3:]


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/check", methods=["POST"])
def create_check():
    data = request.get_json(silent=True) or {}

    number = str(data.get("number", "")).strip()
    duration = data.get("duration")

    if not re.fullmatch(r"62[0-9]{8,13}", number):
        return jsonify({
            "success": False,
            "message": "Format nomor tidak valid."
        }), 400

    if type(duration) is not int or duration not in (30, 60):
        return jsonify({
            "success": False,
            "message": "Pilih durasi 30 atau 60 detik."
        }), 400

    started_at = time.time()

    with connect_db() as db:
        cursor = db.execute("""
            INSERT INTO checks (phone, duration, started_at)
            VALUES (?, ?, ?)
        """, (mask_number(number), duration, started_at))

        check_id = cursor.lastrowid

    return jsonify({
        "success": True,
        "id": check_id,
        "number": mask_number(number),
        "duration": duration
    })


@app.route("/api/check/<int:check_id>")
def get_check(check_id):
    with connect_db() as db:
        row = db.execute(
            "SELECT * FROM checks WHERE id = ?",
            (check_id,)
        ).fetchone()

    if not row:
        return jsonify({
            "success": False,
            "message": "Pemeriksaan tidak ditemukan."
        }), 404

    elapsed = max(0, int(time.time() - row["started_at"]))
    duration = row["duration"]
    completed = elapsed >= duration

    return jsonify({
        "success": True,
        "id": row["id"],
        "number": row["phone"],
        "duration": duration,
        "elapsed": min(elapsed, duration),
        "remaining": max(0, duration - elapsed),
        "progress": min(100, int(elapsed * 100 / duration)),
        "completed": completed,
        "result": (
            "Pemeriksaan lokal selesai. Status akun WhatsApp "
            "belum diverifikasi oleh WhatsApp."
            if completed else None
        )
    })


@app.route("/api/history")
def get_history():
    with connect_db() as db:
        rows = db.execute("""
            SELECT id, phone, duration, created_at
            FROM checks
            ORDER BY id DESC
            LIMIT 20
        """).fetchall()

    return jsonify({
        "success": True,
        "history": [dict(row) for row in rows]
    })


@app.route("/api/stats")
def get_stats():
    with connect_db() as db:
        total = db.execute(
            "SELECT COUNT(*) FROM checks"
        ).fetchone()[0]

    return jsonify({
        "success": True,
        "total": total
    })


@app.errorhandler(404)
def not_found(error):
    if request.path.startswith("/api/"):
        return jsonify({
            "success": False,
            "message": "Endpoint tidak ditemukan."
        }), 404

    return "Halaman tidak ditemukan", 404


@app.errorhandler(500)
def server_error(error):
    return jsonify({
        "success": False,
        "message": "Terjadi kesalahan server."
    }), 500


init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
