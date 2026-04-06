# import cv2
# import numpy as np
# import time

# # Load YOLOv3-tiny
# net = cv2.dnn.readNet("object_detection_model/weights/yolov3-tiny.weights", "object_detection_model/config/yolov3-tiny.cfg")

# # PERFORMANCE BOOST: Set the backend to use CPU optimized settings
# net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
# net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)

# # classes that we have to detect using Object Detection Model
# label_classes = []
# with open("object_detection_model/objectLabels/coco.names","r") as file:
#     label_classes = [name.strip() for name in file.readlines()]

# # Filter for only relevant objects to reduce output processing
# # COCO indices: 63: laptop, 67: cell phone, 73: book
# TARGET_OBJECTS = {"cell phone", "laptop", "book", "person"}

# layer_names = net.getLayerNames()
# output_layers = [layer_names[layer-1] for layer in net.getUnconnectedOutLayers()]

# colors = np.random.uniform(0, 255, size=(len(label_classes), 3))
# font = cv2.FONT_HERSHEY_PLAIN

# def detectObject(frame):
#     labels_this_frame = []
#     height, width, channels = frame.shape

#     # BLOB OPTIMIZATION: Smallest standard size for YOLOv3-tiny is 416x416
#     # Using 320x320 for even more speed while maintaining detection
#     blob = cv2.dnn.blobFromImage(frame, 0.00392, (320, 320), (0, 0, 0), True, crop=False)

#     # Feeding Blob as an input to our Yolov3-tiny model
#     net.setInput(blob)

#     # Output labels received at the output of model
#     outs = net.forward(output_layers)

#     class_ids = []
#     confidences = []
#     boxes = []

#     for out in outs:
#         for detection in out:
#             scores = detection[5:]
#             class_id = np.argmax(scores)
#             confidence = scores[class_id]

#             # Standard confidence threshold
#             if confidence > 0.5:
#                 label = str(label_classes[class_id])
                
#                 # --- OPTIMIZATION: Only process relevant objects ---
#                 if label in TARGET_OBJECTS:
#                     center_x = int(detection[0] * width)
#                     center_y = int(detection[1] * height)
#                     w = int(detection[2] * width)
#                     h = int(detection[3] * height)

#                     x = int(center_x - w / 2)
#                     y = int(center_y - h / 2)

#                     boxes.append([x, y, w, h])
#                     confidences.append(float(confidence))
#                     class_ids.append(class_id)

#     # Non-Max Suppression to remove overlapping boxes
#     indexes = cv2.dnn.NMSBoxes(boxes, confidences, 0.5, 0.4)

#     for i in range(len(boxes)):
#         if i in indexes:
#             label = str(label_classes[class_ids[i]])
#             labels_this_frame.append((label, confidences[i]))

#     return labels_this_frame

from ultralytics import YOLO
import cv2

# Initialize the YOLOv11 nano model
# This model is specifically optimized for real-time webcam performance on a CPU.
# The first time you run this, it will automatically download 'yolo11n.pt' (approx 5MB).
model = YOLO('yolo11n.pt')

def detectObject(frame):
    """
    Scans the provided frame using YOLOv11 and returns a list of detected objects.
    
    Returns:
        labels_this_frame (list): A list of tuples containing (label, confidence)
                                 e.g., [('cell phone', 0.85), ('headphone', 0.72)]
    """
    try:
        # Run inference on the frame
        # stream=True: Optimized for video frames to reduce memory overhead.
        # verbose=False: Prevents the console from being flooded with detection logs.
        results = model(frame, stream=True, verbose=False)
        
        labels_this_frame = []
        
        for r in results:
            # Access detected boxes
            for box in r.boxes:
                # Extract the confidence score (0.0 to 1.0)
                confidence = float(box.conf[0])
                
                # Extract the class ID and look up its name (e.g., 'cell phone')
                class_id = int(box.cls[0])
                class_name = model.names[class_id]
                
                # --- ACCURACY FILTER ---
                # We only count detection if the AI is more than 50% sure. 
                # This prevents "ghost" detections of objects that aren't there.
                if confidence > 0.5: 
                    labels_this_frame.append((class_name, confidence))
                    
        return labels_this_frame

    except Exception as e:
        print(f"Error in YOLO Detection: {e}")
        return []