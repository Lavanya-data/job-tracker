# ============================================================
#  JOB APPLICATION TRACKER
#  Developer : Setti Lavanya
#  Tech Stack: Python, Flask, SQLite, HTML, CSS, JavaScript
# ============================================================

from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)
DATABASE = "jobs.db"

STATUSES = ["Applied", "Interview", "Offer", "Rejected"]

STATUS_COLORS = {
    "Applied":   "#2563EB",
    "Interview": "#D97706",
    "Offer":     "#16A34A",
    "Rejected":  "#DC2626",
}

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            company     TEXT    NOT NULL,
            role        TEXT    NOT NULL,
            status      TEXT    NOT NULL DEFAULT 'Applied',
            date_applied TEXT   NOT NULL,
            salary      TEXT,
            location    TEXT,
            job_link    TEXT,
            note        TEXT,
            created_at  TEXT    NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# ── HOME ──
@app.route("/")
def index():
    conn = get_db()
    search = request.args.get("search", "").strip()

    if search:
        jobs = conn.execute("""
            SELECT * FROM jobs
            WHERE company LIKE ? OR role LIKE ? OR location LIKE ?
            ORDER BY date_applied DESC
        """, (f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
    else:
        jobs = conn.execute("SELECT * FROM jobs ORDER BY date_applied DESC").fetchall()

    # Stats
    total      = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    applied    = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='Applied'").fetchone()[0]
    interviews = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='Interview'").fetchone()[0]
    offers     = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='Offer'").fetchone()[0]
    rejected   = conn.execute("SELECT COUNT(*) FROM jobs WHERE status='Rejected'").fetchone()[0]
    success_rate = round((offers / total * 100), 1) if total > 0 else 0

    # Group by status for kanban
    kanban = {}
    for s in STATUSES:
        kanban[s] = conn.execute(
            "SELECT * FROM jobs WHERE status=? ORDER BY date_applied DESC", (s,)
        ).fetchall()

    conn.close()
    return render_template("index.html",
        jobs=jobs, kanban=kanban, statuses=STATUSES,
        total=total, applied=applied, interviews=interviews,
        offers=offers, rejected=rejected, success_rate=success_rate,
        search=search, today=datetime.now().strftime("%Y-%m-%d"),
        status_colors=STATUS_COLORS
    )

# ── ADD JOB ──
@app.route("/add", methods=["POST"])
def add():
    company      = request.form.get("company","").strip()
    role         = request.form.get("role","").strip()
    status       = request.form.get("status","Applied")
    date_applied = request.form.get("date_applied", datetime.now().strftime("%Y-%m-%d"))
    salary       = request.form.get("salary","").strip()
    location     = request.form.get("location","").strip()
    job_link     = request.form.get("job_link","").strip()
    note         = request.form.get("note","").strip()

    if company and role:
        conn = get_db()
        conn.execute("""
            INSERT INTO jobs (company,role,status,date_applied,salary,location,job_link,note,created_at)
            VALUES (?,?,?,?,?,?,?,?,?)
        """, (company, role, status, date_applied, salary, location, job_link, note,
              datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        conn.close()
    return redirect(url_for("index"))

# ── UPDATE STATUS (called by drag & drop via JavaScript fetch) ──
@app.route("/update-status/<int:job_id>", methods=["POST"])
def update_status(job_id):
    data = request.get_json()
    new_status = data.get("status")
    if new_status in STATUSES:
        conn = get_db()
        conn.execute("UPDATE jobs SET status=? WHERE id=?", (new_status, job_id))
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    return jsonify({"success": False}), 400

# ── UPDATE NOTE ──
@app.route("/update-note/<int:job_id>", methods=["POST"])
def update_note(job_id):
    note = request.form.get("note","").strip()
    conn = get_db()
    conn.execute("UPDATE jobs SET note=? WHERE id=?", (note, job_id))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

# ── DELETE ──
@app.route("/delete/<int:job_id>")
def delete(job_id):
    conn = get_db()
    conn.execute("DELETE FROM jobs WHERE id=?", (job_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    print("✅ Job Tracker DB ready!")
    print("🚀 Open: http://127.0.0.1:5000")
    app.run(debug=True)
