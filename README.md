# Hudoor · Face Recognition Attendance System

Students are logged automatically when they appear in front of a webcam. The system recognizes enrolled faces, writes their name and check-in time to a database, and shows everything on a live dashboard.

![Dashboard](docs/dashboard.png)

- **Detection:** YuNet (OpenCV Zoo)
- **Recognition:** SFace 128-d face embeddings (OpenCV Zoo). Both models are pre-trained, so nothing has to be trained from scratch.
- **Storage:** SQLite · **Dashboard:** Flask + vanilla JavaScript (English / Arabic, RTL aware)

## How it works

![Pipeline](docs/pipeline.svg)

1. **Enroll**: capture several face samples per student and store their embeddings.
2. **Detect**: find every face in each webcam frame.
3. **Recognize**: turn the face into an embedding and compare it with all enrolled students.
4. **Log**: after a match is confirmed in several consecutive frames, save name + timestamp (once per day).
5. **Dashboard**: see who is present, late or absent, browse previous days, export CSV.

## Quick start

Requires Python 3.9+ and a webcam.

```bash
python -m pip install -r requirements.txt
python download_models.py                          # once, ~40 MB

python enroll.py --code 1001 --name "Ahmed Ali"    # every person needs a UNIQUE code
python enroll.py --code 1002 --name "Sara Mostafa"

python recognize.py                                # live attendance, press Q to quit
python dashboard.py                                # in a second terminal -> http://localhost:5000
```

Enroll from photos instead of the webcam:

```bash
python enroll.py --code 1001 --name "Ahmed Ali" --folder photos/ahmed
```

## Dashboard

| Attendance board | Student details |
|---|---|
| ![Attendance board](docs/dashboard.png) | ![Student details](docs/student-details.png) |

| Students | Mobile |
|---|---|
| ![Students](docs/students.png) | <img src="docs/mobile.png" width="260" alt="Mobile view"> |

- Summary cards (present / absent / on time / late) with animated counters
- Week strip to browse previous days, search, status filters and sorting
- Arrival timeline per student relative to class start
- Live toast and row highlight the moment someone checks in
- Click a student to see a 30-day history and attendance rate
- **Students** tab to review or delete people
- CSV export and an English / Arabic switch

## Settings (`config.py`)

| Setting | Default | What it does |
|---|---|---|
| `CLASS_START` | `09:00` | Class start time |
| `LATE_AFTER_MIN` | `10` | Grace period; arriving later counts as late |
| `MATCH_THRESHOLD` | `0.40` | Minimum cosine similarity to accept a match |
| `MIN_MARGIN` | `0.08` | Best student must beat the runner-up by this much, otherwise Unknown |
| `CONFIRM_FRAMES` | `3` | Consecutive frames needed before a check-in is logged |
| `ENROLL_SAMPLES` | `10` | Webcam samples per student |
| `ENROLL_DUP_LIMIT` | `0.90` | Reject a new sample too similar to one already taken |
| `AUGMENT` | `True` | Also store flipped, darker and brighter versions of each sample |
| `CAMERA_INDEX` | `0` | Which webcam to use |

**Tuning:** if enrolled people show as *Unknown*, lower `MIN_MARGIN` (e.g. `0.05`) or `MATCH_THRESHOLD` (e.g. `0.35`). If people are mistaken for each other, raise `MIN_MARGIN` (e.g. `0.12`).

## Avoiding "overfit" enrollment

There is no model training here, but too few or too similar samples make recognition work only in one lighting and pose. To generalize better:

- Enrollment asks for 10 **different** samples: near-duplicates are rejected and blurry frames skipped. Turn your head, change your expression, vary the distance.
- Each sample is stored together with flipped, darker and brighter variants.
- A student's score is the mean of their 2 closest samples, so one lucky sample can't cause a match.
- A clear margin over the runner-up is required, so look-alikes or low-quality faces become *Unknown* instead of the wrong person.

## Project layout

| Path | Purpose |
|---|---|
| `enroll.py` | Capture face samples and an avatar photo for a student |
| `recognize.py` | Webcam → detect → recognize → log name + time |
| `dashboard.py`, `templates/index.html` | Web dashboard and JSON API |
| `core.py` | OpenCV detection / recognition wrapper and matching logic |
| `db.py` | SQLite layer (students, embeddings, attendance) |
| `config.py` | All settings |
| `download_models.py` | Downloads the two ONNX models |
| `reset_data.py` | Deletes all students, face data, attendance and photos |
| `docs/` | Images used in this README |

## Notes

- Each person needs their **own** `--code`. Re-using a code adds samples to the same student (`enroll.py` asks before renaming).
- Restart `recognize.py` after enrolling someone new.
- OpenCV cannot draw Arabic text on the video, so the student code is shown there; the dashboard displays full Arabic names.
- `python dashboard.py` listens on this computer only. `--lan` exposes it to your network, where anyone could delete students.
- To wipe everything: `python reset_data.py`.

## Privacy and limitations

- Face data is personal data. Get consent, and do not commit `attendance.db` or `static/faces/` (both are in `.gitignore`).
- There is no liveness check, so a printed photo or a phone screen can fool the system.
- Accuracy depends on lighting, camera quality and how varied the enrollment samples are.
