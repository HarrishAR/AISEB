import dlib
import cv2
from math import hypot

# Load the existing landmark predictor
predictorModel = 'shape_predictor_model/shape_predictor_68_face_landmarks.dat'
predictor = dlib.shape_predictor(predictorModel)

def calcDistance(pointA, pointB):
    # Calculates the Euclidean distance between point A and B
    return hypot((pointA[0]-pointB[0]), (pointA[1]-pointB[1]))

def mouthTrack(faces, frame):
    # PERFORMANCE BOOST: Convert to grayscale once
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    for face in faces:
        facialLandmarks = predictor(gray, face)

        # Outer lip points (Top: 51, Bottom: 57)
        outerTop = (facialLandmarks.part(51).x, facialLandmarks.part(51).y)
        outerBottom = (facialLandmarks.part(57).x, facialLandmarks.part(57).y)

        # Mouth width for normalization (Left: 48, Right: 54)
        leftCorner = (facialLandmarks.part(48).x, facialLandmarks.part(48).y)
        rightCorner = (facialLandmarks.part(54).x, facialLandmarks.part(54).y)

        # Calculate distances
        vertical_dist = calcDistance(outerTop, outerBottom)
        horizontal_dist = calcDistance(leftCorner, rightCorner)

        # --- OPTIMIZATION: ASPECT RATIO THEORY ---
        # Instead of 'dist > 23', we use the ratio of height to width.
        # This prevents errors if the user moves closer or further
        ratio = vertical_dist / horizontal_dist if horizontal_dist != 0 else 0

        # Standard MAR threshold is usually around 0.3 - 0.4
        if ratio > 0.35:
            cv2.putText(frame, "Mouth Open", (50, 80), cv2.FONT_HERSHEY_PLAIN, 2, (0, 0, 255), 2)
            return "Mouth Open"
        else:
            return "Mouth Close"
            
    return -1