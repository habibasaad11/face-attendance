"""Live attendance: webcam -> detect -> recognize -> log name + timestamp.  Press Q to quit."""
import cv2
import db
from core import FaceEngine, match
from config import CAMERA_INDEX, MATCH_THRESHOLD, CONFIRM_FRAMES

db.init()
engine = FaceEngine()
ids, gallery = db.load_gallery()
if len(ids) == 0:
    raise SystemExit("No students enrolled yet. Run enroll.py first.")

students = {}
streak = {}          # student_id -> consecutive frames matched
checked_in = set()   # already logged during this run
banner, banner_until = "", 0

import time


def label_for(student):
    # OpenCV's built-in font can't draw Arabic, so fall back to the student code
    return student["name"] if student["name"].isascii() else student["code"]


cap = cv2.VideoCapture(CAMERA_INDEX)
print("Camera running. Press Q in the video window to quit.")
while True:
    ok, frame = cap.read()
    if not ok:
        break
    seen_now = set()
    for face in engine.detect(frame):
        x, y, w, h = map(int, face[:4])
        sid, score = match(engine.embed(frame, face), ids, gallery)
        if sid is not None and score >= MATCH_THRESHOLD:
            if sid not in students:
                students[sid] = db.get_student(sid)
            seen_now.add(sid)
            streak[sid] = streak.get(sid, 0) + 1
            if streak[sid] >= CONFIRM_FRAMES and sid not in checked_in:
                checked_in.add(sid)
                if db.log_attendance(sid, score):
                    banner = f"Checked in: {label_for(students[sid])}  {time.strftime('%H:%M:%S')}"
                else:
                    banner = f"Already checked in today: {label_for(students[sid])}"
                banner_until = time.time() + 3
                print(banner)
            color, text = (0, 190, 0), f"{label_for(students[sid])} {score:.2f}"
        else:
            color, text = (0, 0, 220), "Unknown"
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
        cv2.putText(frame, text, (x, max(20, y - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    for sid in list(streak):          # reset streaks for people who left the frame
        if sid not in seen_now:
            streak[sid] = 0
    if time.time() < banner_until:
        cv2.rectangle(frame, (0, 0), (frame.shape[1], 40), (0, 120, 0), -1)
        cv2.putText(frame, banner, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(frame, f"Present today: {len(checked_in)}", (10, frame.shape[0] - 12),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.imshow("Attendance", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break
cap.release()
cv2.destroyAllWindows()
