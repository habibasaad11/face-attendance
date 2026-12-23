import re
from pathlib import Path

BASE = Path(__file__).parent
MODELS_DIR = BASE / "models"
PHOTO_DIR = BASE / "static" / "faces"
DB_PATH = BASE / "attendance.db"

DETECTOR_MODEL = MODELS_DIR / "face_detection_yunet_2023mar.onnx"      # face detection
RECOGNIZER_MODEL = MODELS_DIR / "face_recognition_sface_2021dec.onnx"  # face embeddings (128-d)

DETECT_SCORE = 0.85       # minimum confidence for a detected face
MATCH_THRESHOLD = 0.40    # cosine similarity needed to accept a match (0.363 is OpenCV's default)
CONFIRM_FRAMES = 3        # consecutive frames a person must be matched before logging
CAMERA_INDEX = 0

CLASS_START = "09:00"     # HH:MM, arrivals after CLASS_START + LATE_AFTER_MIN count as late
LATE_AFTER_MIN = 10


def photo_file(code):
    """Avatar path for a student code (made filesystem-safe)."""
    return PHOTO_DIR / (re.sub(r"[^\w-]", "_", str(code)) + ".jpg")
