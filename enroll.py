"""Enroll a student (each person needs their OWN --code).

  Webcam:   python enroll.py --code 1001 --name "Ahmed Ali"
  Photos:   python enroll.py --code 1001 --name "Ahmed Ali" --folder photos/ahmed
"""
import argparse
import time
from pathlib import Path
import cv2
import numpy as np
import db
from core import FaceEngine
from config import CAMERA_INDEX, PHOTO_DIR, photo_file

p = argparse.ArgumentParser()
p.add_argument("--code", required=True, help="unique student ID / code")
p.add_argument("--name", required=True)
p.add_argument("--folder", help="folder of face photos instead of using the webcam")
p.add_argument("--samples", type=int, default=8, help="number of webcam samples")
args = p.parse_args()

db.init()
existing = db.find_student(args.code)
if existing and existing["name"] != args.name:
    ans = input(f'Code {args.code} already belongs to "{existing["name"]}". '
                f'Continue and rename that student (adds samples to them)? (y/N) ')
    if ans.strip().lower() != "y":
        raise SystemExit("Cancelled. Use a different --code for a different person.")

engine = FaceEngine()
sid = db.get_or_create_student(args.code, args.name)
count = 0
photo_saved = False


def save_photo(frame, face):
    """Save a square face crop used as the avatar in the dashboard."""
    x, y, w, h = face[:4]
    cx, cy, side = x + w / 2, y + h / 2, max(w, h) * 1.6
    x0, y0 = int(max(cx - side / 2, 0)), int(max(cy - side / 2, 0))
    x1, y1 = int(min(cx + side / 2, frame.shape[1])), int(min(cy + side / 2, frame.shape[0]))
    crop = frame[y0:y1, x0:x1]
    if crop.size == 0:
        return False
    s = 256 / max(crop.shape[:2])
    ok, buf = cv2.imencode(".jpg", cv2.resize(crop, None, fx=s, fy=s), [cv2.IMWRITE_JPEG_QUALITY, 88])
    if ok:
        PHOTO_DIR.mkdir(parents=True, exist_ok=True)
        buf.tofile(str(photo_file(args.code)))
    return ok


if args.folder:
    for img_path in sorted(Path(args.folder).iterdir()):
        img = cv2.imdecode(np.fromfile(str(img_path), dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            continue
        faces = engine.detect(img)
        if not faces:
            print(f"  no face found in {img_path.name}, skipped")
            continue
        face = engine.largest(faces)
        db.add_embedding(sid, engine.embed(img, face))
        if not photo_saved:
            photo_saved = save_photo(img, face)
        count += 1
else:
    cap = cv2.VideoCapture(CAMERA_INDEX)
    last = 0
    print("Look at the camera and slowly turn your head a little. Press Q to stop.")
    while count < args.samples:
        ok, frame = cap.read()
        if not ok:
            break
        faces = engine.detect(frame)
        view = frame.copy()
        if len(faces) == 1 and time.time() - last > 0.8:
            db.add_embedding(sid, engine.embed(frame, faces[0]))
            if not photo_saved:
                photo_saved = save_photo(frame, faces[0])
            count += 1
            last = time.time()
        for f in faces:
            x, y, w, h = map(int, f[:4])
            cv2.rectangle(view, (x, y), (x + w, y + h), (0, 200, 0), 2)
        msg = f"Captured {count}/{args.samples}" if len(faces) == 1 else "Show exactly one face"
        cv2.putText(view, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 255), 2)
        cv2.imshow("Enroll", view)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()

if count == 0 and not existing:
    db.delete_student(args.code)
    raise SystemExit("No face captured, nothing was saved.")
print(f"Enrolled {args.name} ({args.code}) with {count} new face samples.")
