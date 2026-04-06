import dlib
import cv2
import numpy as np

# Load landmark predictor
shapePredictorModel = 'shape_predictor_model/shape_predictor_68_face_landmarks.dat'
shapePredictor = dlib.shape_predictor(shapePredictorModel)


def count_white_pixels(img):
    return cv2.countNonZero(img)


def gazeDetection(faces, frame):
    """
    Returns:
        'left', 'right', 'down', or 'center'
    """

    if len(faces) == 0:
        return "center"

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Eye landmark indices
    LEFT_EYE = [36, 37, 38, 39, 40, 41]
    RIGHT_EYE = [42, 43, 44, 45, 46, 47]

    for face in faces:
        landmarks = shapePredictor(gray, face)

        # Get eye regions
        left_eye_points = np.array(
            [(landmarks.part(i).x, landmarks.part(i).y) for i in LEFT_EYE],
            np.int32
        )

        right_eye_points = np.array(
            [(landmarks.part(i).x, landmarks.part(i).y) for i in RIGHT_EYE],
            np.int32
        )

        # Bounding box for left eye
        min_x = np.min(left_eye_points[:, 0])
        max_x = np.max(left_eye_points[:, 0])
        min_y = np.min(left_eye_points[:, 1])
        max_y = np.max(left_eye_points[:, 1])

        eye_img = frame[min_y:max_y, min_x:max_x]

        if eye_img.size == 0:
            return "center"

        eye_gray = cv2.cvtColor(eye_img, cv2.COLOR_BGR2GRAY)

        _, threshold_eye = cv2.threshold(
            eye_gray, 70, 255, cv2.THRESH_BINARY_INV
        )

        h, w = threshold_eye.shape

        # ---------------- HORIZONTAL SPLIT ----------------
        left_half = threshold_eye[:, 0:int(w / 2)]
        right_half = threshold_eye[:, int(w / 2):w]

        left_white = count_white_pixels(left_half)
        right_white = count_white_pixels(right_half)

        # ---------------- VERTICAL SPLIT ----------------
        top_half = threshold_eye[0:int(h / 2), :]
        bottom_half = threshold_eye[int(h / 2):h, :]

        top_white = count_white_pixels(top_half)
        bottom_white = count_white_pixels(bottom_half)

        # ---------------- DECISION LOGIC ----------------

        # Horizontal movement
        if left_white > right_white * 1.3:
            cv2.putText(frame, "Looking Right", (20, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
            return "right"

        elif right_white > left_white * 1.3:
            cv2.putText(frame, "Looking Left", (20, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
            return "left"

        # Vertical movement (DOWN detection)
        elif bottom_white > top_white * 1.5:
            cv2.putText(frame, "Looking Down", (20, 150),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
            return "down"

        else:
            return "center"

    return "center"