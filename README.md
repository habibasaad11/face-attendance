# Hudoor · نظام حضور الطلاب بالتعرف على الوجه

Face-recognition attendance system. A webcam recognizes enrolled students and logs their name and check-in time automatically; a live dashboard shows who is in, who is late and who is absent.

- **Detection:** YuNet (OpenCV Zoo) · **Recognition:** SFace 128-d embeddings (OpenCV Zoo). Pre-trained, nothing to train.
- **Storage:** SQLite (`attendance.db`) · **Dashboard:** Flask + vanilla JS (Arabic / English, RTL aware)

## Quick start
```bash
python -m pip install -r requirements.txt
python download_models.py                                   # once, ~40 MB
python enroll.py --code 1001 --name "Ahmed Ali"             # one UNIQUE code per person
python enroll.py --code 1002 --name "Sara"
python recognize.py                                         # live attendance, press Q to quit
python dashboard.py                                         # second terminal -> http://localhost:5000
```
Enroll from photos instead of the webcam: `python enroll.py --code 1001 --name "Ahmed" --folder photos/ahmed`

## Dashboard
- Summary cards (present / absent / on time / late) with animated counters
- Week strip to browse previous days, search, status filters, sort
- Arrival timeline per student relative to class start, live toast + highlight when someone checks in
- Click a student for a 30-day history and attendance rate; **Students** tab to review or delete people
- CSV export, Arabic/English switch

## Project layout
| File | Purpose |
|---|---|
| `enroll.py` | capture face samples + avatar photo for a student |
| `recognize.py` | webcam → detect → recognize → log name + time |
| `dashboard.py`, `templates/index.html` | web dashboard and API |
| `core.py` | OpenCV detection/recognition wrapper |
| `db.py` | SQLite layer (students, embeddings, attendance) |
| `config.py` | thresholds, class start time, late grace period |
| `reset_data.py` | wipe all students, face data, attendance and photos |

## Settings (`config.py`)
`CLASS_START` (default `09:00`) and `LATE_AFTER_MIN` (10) decide on-time vs late. `MATCH_THRESHOLD` (0.40): lower it if enrolled people show as Unknown, raise it if people are mistaken for each other. `CONFIRM_FRAMES` (3) frames are needed before a check-in is logged.

## Notes
- Each person needs their **own** `--code`. Re-using a code adds samples to the same student (enroll.py asks before renaming).
- Restart `recognize.py` after enrolling someone new.
- OpenCV can't draw Arabic text on the video, so the student code is shown there; the dashboard shows full Arabic names.
- Face data is personal data: get consent, don't commit `attendance.db` or `static/faces/` (already in `.gitignore`).
- `python dashboard.py` listens on this computer only; `--lan` exposes it to your network (anyone there could delete students).
- Not liveness-aware: a printed photo can fool it.

---

## بالعربي
1. ثبّتي المكتبات: `python -m pip install -r requirements.txt` ثم `python download_models.py`
2. سجّلي كل شخص بكود مختلف: `python enroll.py --code 1001 --name "اسمك"`
3. شغّلي الحضور: `python recognize.py` (Q للخروج) والداشبورد: `python dashboard.py` ثم افتحي `http://localhost:5000`
4. لمسح كل الداتا: `python reset_data.py`
