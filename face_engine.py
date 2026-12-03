"""Deep-learning face engine (replaces the old Haar + LBPH model).

* YuNet  - finds every face in a frame (several people at once, angles, glasses, beards).
* SFace  - turns each aligned face into a 128-number "faceprint"; faces of the same
           person have similar faceprints, look-alikes (e.g. two bearded men) do not.

Matching rules that keep look-alikes apart:
* a face must be similar enough to a student (MATCH_THRESHOLD), and
* clearly more similar to that student than to anyone else (MARGIN), otherwise it is
  shown as "Not sure" instead of guessing;
* two faces in the same frame can never get the same student;
* a name is only confirmed after it wins most of the recent frames (FaceTracker).
"""
import os
import urllib.request
from collections import Counter, deque

import cv2
import numpy as np

from config import asset

DETECTOR_MODEL = asset("models", "face_detection_yunet_2023mar.onnx")
RECOGNIZER_MODEL = asset("models", "face_recognition_sface_2021dec.onnx")

# Official OpenCV Zoo models, downloaded automatically the first time they are needed
_ZOO = "https://github.com/opencv/opencv_zoo/raw/main/models/"
MODEL_URLS = {
    DETECTOR_MODEL: _ZOO + "face_detection_yunet/face_detection_yunet_2023mar.onnx",
    RECOGNIZER_MODEL: _ZOO + "face_recognition_sface/face_recognition_sface_2021dec.onnx",
}


def ensure_models():
    """Download the face models into models/ if they are missing (about 39 MB, once)."""
    for path, url in MODEL_URLS.items():
        if os.path.exists(path) and os.path.getsize(path) > 100_000:
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print(f"Downloading {os.path.basename(path)} (first run only)...")
        tmp = path + ".part"
        urllib.request.urlretrieve(url, tmp)
        os.replace(tmp, path)

MATCH_THRESHOLD = 0.60   # tested: look-alikes score up to 0.55, the same person 0.79+
MARGIN = 0.08            # best student must beat the next-best student by this much
TOP_K = 5                # per student, average of the K most similar sample photos

UNKNOWN = "unknown"
UNSURE = "unsure"


class FaceEngine:
    def __init__(self, min_face_score=0.8):
        ensure_models()
        self.detector = cv2.FaceDetectorYN.create(DETECTOR_MODEL, "", (320, 320), min_face_score, 0.3, 5000)
        self.photo_detector = cv2.FaceDetectorYN.create(DETECTOR_MODEL, "", (320, 320), 0.5, 0.3, 50)
        self.recognizer = cv2.FaceRecognizerSF.create(RECOGNIZER_MODEL, "")

    @staticmethod
    def _run(detector, img):
        h, w = img.shape[:2]
        detector.setInputSize((w, h))
        _, faces = detector.detect(img)
        return [] if faces is None else list(faces)

    def detect(self, frame):
        """All faces in a BGR frame. Each face: [x, y, w, h, 5 landmarks..., score]."""
        return self._run(self.detector, frame)

    def embed(self, img, face):
        """Unit-length faceprint of one detected face."""
        feat = self.recognizer.feature(self.recognizer.alignCrop(img, face)).flatten()
        return feat / (np.linalg.norm(feat) + 1e-9)

    def embed_photo(self, img):
        """Faceprint of a stored sample photo (one face). Returns None if no face found."""
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        pad = max(img.shape[:2]) // 4        # old photos are tightly cropped: add a border
        img = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        faces = self._run(self.photo_detector, img)
        if not faces:
            return None
        return self.embed(img, max(faces, key=lambda f: f[2] * f[3]))


def crop_sample(frame, face, size=320):
    """Colour square crop around a face with margin, as stored for training."""
    x, y, w, h = [int(v) for v in face[:4]]
    cx, cy, side = x + w // 2, y + h // 2, int(max(w, h) * 1.6)
    x0, y0 = max(cx - side // 2, 0), max(cy - side // 2, 0)
    x1, y1 = min(cx + side // 2, frame.shape[1]), min(cy + side // 2, frame.shape[0])
    return cv2.resize(frame[y0:y1, x0:x1], (size, size))


class Gallery:
    """Faceprints of all students' sample photos."""

    def __init__(self, ids, feats):
        self.ids = np.asarray(ids)
        self.feats = np.asarray(feats, np.float32)
        self.students = [int(s) for s in np.unique(self.ids)]
        self._rows = {s: np.where(self.ids == s)[0] for s in self.students}

    def scores(self, feat):
        """Similarity of one faceprint to every student."""
        sims = self.feats @ feat
        return {s: float(np.sort(sims[r])[-TOP_K:].mean()) for s, r in self._rows.items()}

    def match_all(self, feats):
        """Match every face in a frame. Returns [(student_id | UNKNOWN | UNSURE, score)]."""
        all_scores = [self.scores(f) for f in feats]
        # Greedy one-to-one assignment: highest similarity first, one student per face
        pairs = sorted(((sc, i, s) for i, d in enumerate(all_scores) for s, sc in d.items()
                        if sc >= MATCH_THRESHOLD), reverse=True)
        taken_faces, taken_students, assigned = set(), set(), {}
        for sc, i, s in pairs:
            if i not in taken_faces and s not in taken_students:
                assigned[i] = (s, sc)
                taken_faces.add(i)
                taken_students.add(s)

        results = []
        for i, d in enumerate(all_scores):
            if i not in assigned:
                best = max(d.values(), default=0.0)
                results.append((UNSURE if best >= MATCH_THRESHOLD else UNKNOWN, best))
                continue
            s, sc = assigned[i]
            # Runner-up among students not claimed by another face in this frame
            others = [v for t, v in d.items() if t != s and (t not in taken_students)]
            runner_up = max(others, default=0.0)
            results.append((s, sc) if sc - runner_up >= MARGIN else (UNSURE, sc))
        return results


class FaceTracker:
    """Follows faces across frames so a name only shows once it wins most recent frames."""

    def __init__(self, history=10, needed=5):
        self.tracks = []          # each: {"box", "votes": deque, "missed"}
        self.history, self.needed = history, needed

    @staticmethod
    def _iou(a, b):
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        ix = max(0, min(ax + aw, bx + bw) - max(ax, bx))
        iy = max(0, min(ay + ah, by + bh) - max(ay, by))
        inter = ix * iy
        return inter / float(aw * ah + bw * bh - inter + 1e-9)

    def update(self, boxes, labels):
        """boxes: [(x,y,w,h)], labels: per-frame results. Returns stable label per box."""
        used, out = set(), []
        for box, label in zip(boxes, labels):
            best, best_iou = None, 0.3
            for t in self.tracks:
                iou = self._iou(box, t["box"])
                if id(t) not in used and iou > best_iou:
                    best, best_iou = t, iou
            if best is None:
                best = {"votes": deque(maxlen=self.history), "missed": 0}
                self.tracks.append(best)
            used.add(id(best))
            best["box"], best["missed"] = box, 0
            best["votes"].append(label[0])
            winner, count = Counter(best["votes"]).most_common(1)[0]
            out.append(winner if count >= min(self.needed, len(best["votes"])) and len(best["votes"]) >= 3
                       else "checking")
        for t in self.tracks:
            if id(t) not in used:
                t["missed"] += 1
        self.tracks = [t for t in self.tracks if t["missed"] < 8]
        return out
