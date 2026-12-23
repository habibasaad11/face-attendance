"""Attendance dashboard.

  python dashboard.py          -> http://localhost:5000  (this computer only)
  python dashboard.py --lan    -> also reachable from other devices on your network
"""
import argparse
import csv
import io
from datetime import date
from urllib.parse import quote
from flask import Flask, jsonify, render_template, request, Response, abort
import db
from config import CLASS_START, LATE_AFTER_MIN, photo_file

app = Flask(__name__)
db.init()


def _day():
    return request.args.get("day") or date.today().strftime("%Y-%m-%d")


def _photo(code):
    p = photo_file(code)
    return f"/static/faces/{quote(p.name)}?v={int(p.stat().st_mtime)}" if p.exists() else None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/summary")
def summary():
    day = _day()
    rows = db.day_summary(day)
    for r in rows:
        r["photo"] = _photo(r["code"])
    counts = {k: sum(1 for r in rows if r["status"] == k) for k in ("ontime", "late", "absent")}
    counts["total"] = len(rows)
    return jsonify(day=day, today=day == date.today().isoformat(), class_start=CLASS_START,
                   late_after=LATE_AFTER_MIN, students=rows, counts=counts)


@app.route("/api/students")
def students():
    rows = db.students_with_rates()
    for r in rows:
        r["photo"] = _photo(r["code"])
    return jsonify(students=rows)


@app.route("/api/student/<code>")
def student(code):
    row = db.find_student(code)
    if not row:
        abort(404)
    info = next(r for r in db.students_with_rates() if r["code"] == code)
    return jsonify(code=code, name=row["name"], photo=_photo(code), rate=info["rate"],
                   present_days=info["present_days"], class_days=info["class_days"],
                   history=db.history(code))


@app.route("/api/student/<code>", methods=["DELETE"])
def delete_student(code):
    if not db.delete_student(code):
        abort(404)
    photo_file(code).unlink(missing_ok=True)
    return jsonify(ok=True)


@app.route("/export.csv")
def export():
    day = _day()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["code", "name", "status", "time"])
    for r in db.day_summary(day):
        w.writerow([r["code"], r["name"], r["status"], r["time"] or ""])
    return Response("\ufeff" + buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=attendance-{day}.csv"})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lan", action="store_true", help="allow other devices on the network (they can also delete students)")
    ap.add_argument("--port", type=int, default=5000)
    a = ap.parse_args()
    app.run(host="0.0.0.0" if a.lan else "127.0.0.1", port=a.port, debug=False)
