"""Thin wrapper around OpenCV's YuNet (detection) and SFace (recognition) models."""
import sys
import cv2
import numpy as np
from config import DETECTOR_MODEL, RECOGNIZER_MODEL, DETECT_SCORE


class FaceEngine:
    def __init__(self):
        for m in (DETECTOR_MODEL, RECOGNIZER_MODEL):
            if not m.exists():
                sys.exit(f"Missing model {m.name}. Run:  python download_models.py")
        self.detector = cv2.FaceDetectorYN.create(str(DETECTOR_MODEL), "", (320, 320), DETECT_SCORE, 0.3, 5000)
        self.recognizer = cv2.FaceRecognizerSF.create(str(RECOGNIZER_MODEL), "")

    def detect(self, frame):
        h, w = frame.shape[:2]
        self.detector.setInputSize((w, h))
        _, faces = self.detector.detect(frame)
        return [] if faces is None else list(faces)

    def embed(self, frame, face):
        aligned = self.recognizer.alignCrop(frame, face)
        feat = self.recognizer.feature(aligned).astype(np.float32).ravel()
        return feat / np.linalg.norm(feat)

    @staticmethod
    def largest(faces):
        return max(faces, key=lambda f: f[2] * f[3])


def match(embedding, ids, gallery):
    """Cosine similarity against every enrolled sample; returns (student_id, score) of the best one."""
    if len(ids) == 0:
        return None, 0.0
    sims = gallery @ embedding
    i = int(np.argmax(sims))
    return int(ids[i]), float(sims[i])
