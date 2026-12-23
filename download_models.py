"""Download the two pre-trained ONNX models from the OpenCV Zoo (about 40 MB total)."""
import urllib.request
from config import MODELS_DIR, DETECTOR_MODEL, RECOGNIZER_MODEL

BASE = "https://github.com/opencv/opencv_zoo/raw/main/models"
FILES = {
    DETECTOR_MODEL: f"{BASE}/face_detection_yunet/{DETECTOR_MODEL.name}",
    RECOGNIZER_MODEL: f"{BASE}/face_recognition_sface/{RECOGNIZER_MODEL.name}",
}

MODELS_DIR.mkdir(exist_ok=True)
for path, url in FILES.items():
    if path.exists() and path.stat().st_size > 100_000:
        print(f"already there: {path.name}")
        continue
    print(f"downloading {path.name} ...")
    urllib.request.urlretrieve(url, path)
    print(f"  saved ({path.stat().st_size / 1e6:.1f} MB)")
print("done.")
