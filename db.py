import sqlite3
from contextlib import contextmanager
from datetime import datetime, date, timedelta
import numpy as np
from config import DB_PATH, CLASS_START, LATE_AFTER_MIN


@contextmanager
def session():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")  # dashboard can read while the camera script writes
    c.execute("PRAGMA foreign_keys=ON")
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init():
    with session() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS embeddings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            vec BLOB NOT NULL
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            day TEXT NOT NULL,
            time TEXT NOT NULL,
            score REAL,
            UNIQUE(student_id, day)
        );
        """)


# ---------- students & embeddings ----------
def find_student(code):
    with session() as c:
        return c.execute("SELECT * FROM students WHERE code=?", (code,)).fetchone()


def get_or_create_student(code, name):
    with session() as c:
        row = c.execute("SELECT id FROM students WHERE code=?", (code,)).fetchone()
        if row:
            c.execute("UPDATE students SET name=? WHERE id=?", (name, row["id"]))
            return row["id"]
        return c.execute("INSERT INTO students(code,name) VALUES(?,?)", (code, name)).lastrowid


def delete_student(code):
    with session() as c:
        return c.execute("DELETE FROM students WHERE code=?", (code,)).rowcount == 1


def add_embedding(student_id, vec):
    vec = np.asarray(vec, dtype=np.float32).ravel()
    vec = vec / np.linalg.norm(vec)
    with session() as c:
        c.execute("INSERT INTO embeddings(student_id,vec) VALUES(?,?)", (student_id, vec.tobytes()))


def load_gallery():
    """Return (student_ids, matrix) where each row is one normalized embedding."""
    with session() as c:
        rows = c.execute("SELECT student_id, vec FROM embeddings").fetchall()
    if not rows:
        return np.empty(0, dtype=int), np.empty((0, 128), dtype=np.float32)
    ids = np.array([r["student_id"] for r in rows])
    mat = np.stack([np.frombuffer(r["vec"], dtype=np.float32) for r in rows])
    return ids, mat


def get_student(student_id):
    with session() as c:
        return c.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()


# ---------- attendance ----------
def log_attendance(student_id, score):
    """Insert today's record once per student. Returns True if this is a new check-in."""
    now = datetime.now()
    with session() as c:
        cur = c.execute(
            "INSERT OR IGNORE INTO attendance(student_id,day,time,score) VALUES(?,?,?,?)",
            (student_id, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), float(score)),
        )
        return cur.rowcount == 1


def _secs(hms):
    parts = [int(p) for p in hms.split(":")]
    parts += [0] * (3 - len(parts))
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def offset_min(t):
    """Minutes after class start (negative = early)."""
    return round((_secs(t) - _secs(CLASS_START)) / 60)


def status_for(t):
    if not t:
        return "absent"
    return "ontime" if _secs(t) <= _secs(CLASS_START) + LATE_AFTER_MIN * 60 else "late"


def day_summary(day):
    with session() as c:
        rows = c.execute("""
            SELECT s.code, s.name, a.time, a.score
            FROM students s
            LEFT JOIN attendance a ON a.student_id = s.id AND a.day = ?
            ORDER BY s.name
        """, (day,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["status"] = status_for(d["time"])
        d["offset"] = offset_min(d["time"]) if d["time"] else None
        out.append(d)
    return out


def students_with_rates(n=30):
    """Every student with attendance rate over the last n days (only days when anyone attended count)."""
    start = (date.today() - timedelta(days=n - 1)).isoformat()
    with session() as c:
        class_days = c.execute("SELECT COUNT(DISTINCT day) FROM attendance WHERE day>=?", (start,)).fetchone()[0]
        rows = c.execute("""
            SELECT s.code, s.name, COUNT(a.id) AS present
            FROM students s LEFT JOIN attendance a ON a.student_id = s.id AND a.day >= ?
            GROUP BY s.id ORDER BY s.name
        """, (start,)).fetchall()
    return [{"code": r["code"], "name": r["name"], "present_days": r["present"], "class_days": class_days,
             "rate": (r["present"] / class_days) if class_days else None} for r in rows]


def history(code, n=30):
    days = [(date.today() - timedelta(days=d)).isoformat() for d in range(n - 1, -1, -1)]
    with session() as c:
        class_days = {r["day"] for r in c.execute("SELECT DISTINCT day FROM attendance WHERE day>=?", (days[0],))}
        mine = {r["day"]: r["time"] for r in c.execute("""
            SELECT a.day, a.time FROM attendance a JOIN students s ON s.id=a.student_id
            WHERE s.code=? AND a.day>=?""", (code, days[0]))}
    out = []
    for d in days:
        t = mine.get(d)
        out.append({"day": d, "time": t,
                    "status": status_for(t) if t else ("absent" if d in class_days else "off")})
    return out
