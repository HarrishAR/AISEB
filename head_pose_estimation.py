import numpy as np
import dlib
import cv2
import math

# Load landmark predictor
shapePredictorModel = 'shape_predictor_model/shape_predictor_68_face_landmarks.dat'
shapePredictor = dlib.shape_predictor(shapePredictorModel)


# 3D model points of human face
model_points = np.array([
    (0.0, 0.0, 0.0),             # Nose tip
    (0.0, -330.0, -65.0),        # Chin
    (-225.0, 170.0, -135.0),     # Left eye left corner
    (225.0, 170.0, -135.0),      # Right eye right corner
    (-150.0, -150.0, -125.0),    # Left mouth corner
    (150.0, -150.0, -125.0)      # Right mouth corner
])


def get_head_pose_angles(rotation_vector):
    """
    Convert rotation vector to Euler angles (pitch, yaw, roll)
    """
    rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
    pose_matrix = cv2.hconcat((rotation_matrix, np.zeros((3, 1))))
    _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(pose_matrix)

    pitch = float(euler_angles[0])
    yaw = float(euler_angles[1])
    roll = float(euler_angles[2])

    return pitch, yaw, roll


def head_pose_detection(faces, frame):
    """
    Returns:
        "Head Down", "Head Up", "Head Left", "Head Right" or -1
    """

    if len(faces) == 0:
        return -1

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Camera internals
    size = frame.shape
    focal_length = size[1]
    center = (size[1] / 2, size[0] / 2)

    camera_matrix = np.array(
        [[focal_length, 0, center[0]],
         [0, focal_length, center[1]],
         [0, 0, 1]], dtype="double"
    )

    dist_coeffs = np.zeros((4, 1))

    for face in faces:

        landmarks = shapePredictor(gray, face)

        image_points = np.array([
            (landmarks.part(30).x, landmarks.part(30).y),  # Nose tip
            (landmarks.part(8).x, landmarks.part(8).y),    # Chin
            (landmarks.part(36).x, landmarks.part(36).y),  # Left eye left corner
            (landmarks.part(45).x, landmarks.part(45).y),  # Right eye right corner
            (landmarks.part(48).x, landmarks.part(48).y),  # Left mouth corner
            (landmarks.part(54).x, landmarks.part(54).y)   # Right mouth corner
        ], dtype="double")

        success, rotation_vector, translation_vector = cv2.solvePnP(
            model_points,
            image_points,
            camera_matrix,
            dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE
        )

        if not success:
            return -1

        pitch, yaw, roll = get_head_pose_angles(rotation_vector)

        # ---------------- THRESHOLDS ----------------
        # These are realistic thresholds for cheating detection
        PITCH_THRESHOLD = 12  # Up / Down
        YAW_THRESHOLD = 12   # Left / Right

        if pitch > PITCH_THRESHOLD:
            cv2.putText(frame, "Head Down", (20, 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            return "Head Down"

        elif pitch < -PITCH_THRESHOLD:
            cv2.putText(frame, "Head Up", (20, 80),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            return "Head Up"

        elif yaw > YAW_THRESHOLD:
            cv2.putText(frame, "Head Right", (20, 110),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            return "Head Right"

        elif yaw < -YAW_THRESHOLD:
            cv2.putText(frame, "Head Left", (20, 110),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            return "Head Left"

        else:
            return -1

    return -1