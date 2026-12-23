"""Delete ALL saved data: students, face samples, attendance log and avatar photos.

  python reset_data.py        (asks for confirmation)
  python reset_data.py --yes  (no question)
"""
import sys
from config import DB_PATH, PHOTO_DIR

if "--yes" not in sys.argv and input("Delete ALL students, face data and attendance? (y/N) ").strip().lower() != "y":
    raise SystemExit("Cancelled.")

removed = 0
for suffix in ("", "-wal", "-shm"):
    f = DB_PATH.with_name(DB_PATH.name + suffix)
    if f.exists():
        f.unlink()
        removed += 1
for f in PHOTO_DIR.glob("*.jpg"):
    f.unlink()
    removed += 1
print(f"Done. Removed {removed} file(s).")
