import cv2
import time
import threading
import traceback
import numpy as np
from datetime import datetime

try:
    import sounddevice as sd
except ImportError:
    print("Install sounddevice: pip install sounddevice numpy")

from facial_detections import detectFace
from mouth_tracking import mouthTrack
from object_detection import detectObject
from eye_tracker import gazeDetection
from head_pose_estimation import head_pose_detection


# ---------------- GLOBALS ----------------
malpractice_counter = 0
last_ai_status = "AI Initializing..."
running = True
current_frame = None
frame_lock = threading.Lock()


# ---------------- RESET SESSION ----------------
def reset_session():
    global malpractice_counter, last_ai_status
    malpractice_counter = 0
    last_ai_status = "System Starting..."
    with open("activity.txt", "w") as f:
        f.write(f"--- New Exam Started at {datetime.now()} ---\n")

reset_session()


# ---------------- AUDIO ----------------
def get_audio_volume():
    try:
        duration = 0.2
        fs = 44100
        recording = sd.rec(int(duration * fs), samplerate=fs, channels=1, dtype='float32')
        sd.wait()
        return np.linalg.norm(recording) * 10
    except:
        return 0


def log_violation(message):
    with open("activity.txt", "a") as f:
        f.write(f"{datetime.now()} - {message}\n")


# ---------------- AI WORKER ----------------
def ai_worker():
    global malpractice_counter, last_ai_status, current_frame, running

    last_warning_time = 0
    warning_cooldown = 4  # seconds

    away_start_time = None
    MAX_AWAY_DURATION = 2  # seconds allowed looking away

    while running:

        if current_frame is None:
            continue

        with frame_lock:
            frame = current_frame.copy()

        try:
            proc_frame = cv2.resize(frame, (640, 480))
            frame_h, frame_w, _ = proc_frame.shape

            suspicion_score = 0
            reasons = []

            faceCount, faces = detectFace(proc_frame)

            # ---------------- AUDIO ----------------
            volume = get_audio_volume()
            if volume > 7:
                suspicion_score += 3
                reasons.append("Loud Audio")

            # ---------------- OBJECT DETECTION ----------------
            objects = detectObject(proc_frame)
            detected_items = [obj[0].lower() for obj in objects]

            forbidden = ['cell phone', 'book', 'laptop', 'remote']
            if any(item in detected_items for item in forbidden):
                suspicion_score += 6
                reasons.append("Forbidden Object")

            # ---------------- FACE CONDITIONS ----------------
            if faceCount == 0:
                suspicion_score += 6
                reasons.append("No Face Detected")

            elif faceCount > 1:
                suspicion_score += 6
                reasons.append("Multiple People Detected")

            elif faceCount == 1:

                face = faces[0]
                x = face.left()
                y = face.top()
                w = face.width()
                h = face.height()

                face_area = w * h
                frame_area = frame_w * frame_h

                # Face too far
                if face_area < 0.10 * frame_area:
                    suspicion_score += 4
                    reasons.append("Face Too Far")

                # Face not centered (strict margin)
                margin = 60
                if x < margin or y < margin or (x + w) > (frame_w - margin) or (y + h) > (frame_h - margin):
                    suspicion_score += 4
                    reasons.append("Face Not Centered")

                # ---------------- STRICT GAZE MONITOR ----------------
                gaze = gazeDetection(faces, proc_frame)
                current_time = time.time()

                if gaze in ['left', 'right', 'down']:

                    if away_start_time is None:
                        away_start_time = current_time

                    elif current_time - away_start_time > MAX_AWAY_DURATION:
                        suspicion_score += 5
                        reasons.append(f"Sustained Looking {gaze}")
                        away_start_time = current_time

                else:
                    away_start_time = None

                # ---------------- HEAD POSE ----------------
                head_status = head_pose_detection(faces, proc_frame)

                if head_status in ["Head Down", "Head Left", "Head Right"]:
                    suspicion_score += 5
                    reasons.append(head_status)

                # ---------------- MOUTH ----------------
                mouth_status = mouthTrack(faces, proc_frame)
                if mouth_status == "Mouth Open":
                    suspicion_score += 3
                    reasons.append("Talking")

            # ---------------- FINAL DECISION ----------------
            current_time = time.time()

            if suspicion_score >= 5:
                if current_time - last_warning_time > warning_cooldown:

                    malpractice_counter += 1
                    last_warning_time = current_time

                    message = ", ".join(reasons)
                    last_ai_status = f"WARNING {malpractice_counter}/5: {message}"

                    log_violation(message)
                    print(last_ai_status)

            else:
                last_ai_status = "Status: OK"

            time.sleep(0.2)

        except Exception as e:
            traceback.print_exc()
            time.sleep(1)


# ---------------- VIDEO STREAM ----------------
def proctoringAlgo():
    global current_frame, running, last_ai_status

    cam = cv2.VideoCapture(0)
    ai_thread = threading.Thread(target=ai_worker, daemon=True)
    ai_thread.start()

    while running:
        ret, frame = cam.read()
        if not ret:
            break

        with frame_lock:
            current_frame = frame.copy()

        cv2.putText(frame, last_ai_status, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        _, buffer = cv2.imencode('.jpg', frame)

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' +
               buffer.tobytes() +
               b'\r\n')

    cam.release()