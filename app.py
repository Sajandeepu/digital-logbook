from flask import Flask, render_template, request, send_from_directory, redirect
import sqlite3
import hashlib
from datetime import datetime
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

DB_NAME = "logbook.db"

# ---------- DATABASE ----------
def get_db():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def init_db():
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_data TEXT,
            file_name TEXT,
            file_hash TEXT,
            timestamp TEXT,
            prev_hash TEXT,
            curr_hash TEXT
        )
    """)
    db.commit()
    db.close()

init_db()

# ---------- HASH ----------
def generate_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()

# ---------- HOME (NO LOG DISPLAY) ----------
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        db = get_db()
        cur = db.cursor()

        log_data = request.form["log"]
        file = request.files.get("file")
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cur.execute("SELECT curr_hash FROM logs ORDER BY id DESC LIMIT 1")
        last = cur.fetchone()
        prev_hash = last[0] if last else "0"

        file_name = None
        file_hash = "NO_FILE"

        if file and file.filename:
            filename = secure_filename(file.filename)
            path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(path)

            with open(path, "rb") as f:
                file_hash = hashlib.sha256(f.read()).hexdigest()

            file_name = filename

        curr_hash = generate_hash(
            str(log_data) + str(file_hash) + str(timestamp) + str(prev_hash)
        )

        cur.execute("""
            INSERT INTO logs (log_data, file_name, file_hash, timestamp, prev_hash, curr_hash)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (log_data, file_name, file_hash, timestamp, prev_hash, curr_hash))

        db.commit()
        db.close()

        return redirect("/")

    return render_template("index.html")

# ---------- VIEW LOGS ----------
@app.route("/logs")
def view_logs():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM logs ORDER BY id ASC")
    rows = cur.fetchall()

    logs = []
    prev_hash = "0"

    for row in rows:
        recalculated = generate_hash(
            str(row[1]) + str(row[3]) + str(row[4]) + str(prev_hash)
        )
        status = "SAFE" if recalculated == row[6] else "TAMPERED"

        logs.append({
            "id": row[0],
            "data": row[1],
            "file": row[2],
            "time": row[4],
            "status": status
        })

        prev_hash = row[6]

    db.close()
    return render_template("logs.html", logs=logs)

# ---------- DELETE ----------
@app.route("/delete/<int:log_id>", methods=["POST"])
def delete_log(log_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM logs WHERE id = ?", (log_id,))
    db.commit()
    db.close()
    return redirect("/logs")

# ---------- DOWNLOAD ----------
@app.route("/download/<filename>")
def download(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)

# ---------- VERIFY ----------
@app.route("/verify")
def verify():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM logs ORDER BY id ASC")
    rows = cur.fetchall()

    prev_hash = "0"
    integrity = True

    for row in rows:
        recalculated = generate_hash(
            str(row[1]) + str(row[3]) + str(row[4]) + str(prev_hash)
        )
        if recalculated != row[6]:
            integrity = False
            break
        prev_hash = row[6]

    db.close()
    return render_template("verify.html", integrity=integrity)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)

