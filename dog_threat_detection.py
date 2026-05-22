import cv2
import time
import numpy as np
from ultralytics import YOLO
from datetime import datetime
from twilio_server import make_call

# ==============================
# SETTINGS
# ==============================

MODEL_PATH = "models/yolov8n.pt"
CAMERA_INDEX = 0   # LAPTOP WEBCAM

PERSON_CONF = 0.25
DOG_CONF = 0.20

THREAT_FRAMES_REQUIRED = 2
COOLDOWN_SECONDS = 25

DISTANCE_THRESHOLD = 180       # dog close to human
APPROACH_THRESHOLD = 8         # movement toward person
FAST_MOVE_THRESHOLD = 20       # aggressive motion

# ==============================

model = YOLO(MODEL_PATH)
cap = cv2.VideoCapture(CAMERA_INDEX)

if not cap.isOpened():
    print("Camera not opening.")
    exit()

last_alert_time = 0
threat_counter = 0

prev_dog_center = None
prev_distance = None
fps_time = time.time()

print("System started...")

while True:

    ret, frame = cap.read()
    if not ret:
        continue

    frame = cv2.resize(frame, (640, 480))

    results = model(frame, verbose=False)

    person_box = None
    dog_box = None

    # =========================
    # CONSTANT TERMINAL SCAN
    # =========================
    print("Scanning frame...")

    for r in results:
        boxes = r.boxes

        for box in boxes:

            cls = int(box.cls[0])
            conf = float(box.conf[0])

            label = model.names[cls]
            x1, y1, x2, y2 = map(int, box.xyxy[0])

            if label == "person" and conf > PERSON_CONF:
                person_box = (x1, y1, x2, y2)
                cv2.rectangle(frame,(x1,y1),(x2,y2),(0,255,0),2)
                cv2.putText(frame,f"person {conf:.2f}",
                            (x1,y1-10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.6,(0,255,0),2)

            if label == "dog" and conf > DOG_CONF:
                dog_box = (x1,y1,x2,y2)
                cv2.rectangle(frame,(x1,y1),(x2,y2),(0,0,255),2)
                cv2.putText(frame,f"dog {conf:.2f}",
                            (x1,y1-10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.6,(0,0,255),2)

    threat = False

    # =========================
    # THREAT LOGIC
    # =========================

    if dog_box and person_box:

        px1,py1,px2,py2 = person_box
        dx1,dy1,dx2,dy2 = dog_box

        person_center = ((px1+px2)//2, (py1+py2)//2)
        dog_center = ((dx1+dx2)//2, (dy1+dy2)//2)

        # distance between dog & person
        distance = np.linalg.norm(
            np.array(person_center) - np.array(dog_center)
        )

        # draw line
        cv2.line(frame, dog_center, person_center, (255,255,0),2)

        # ---------------------------
        # PRIORITY 1:
        # DOG RUNNING TOWARD HUMAN
        # ---------------------------
        if prev_distance is not None:
            distance_change = prev_distance - distance

            if distance_change > APPROACH_THRESHOLD:
                print("High confidence: dog moving toward human")
                threat = True

        # ---------------------------
        # PRIORITY 2:
        # FAST MOTION = JUMP/ATTACK
        # ---------------------------
        if prev_dog_center is not None:
            movement = np.linalg.norm(
                np.array(dog_center) - np.array(prev_dog_center)
            )

            if movement > FAST_MOVE_THRESHOLD:
                print("High confidence: aggressive movement")
                threat = True

        # ---------------------------
        # ONLY NEAR HUMAN = NO ALERT
        # ---------------------------
        if distance < DISTANCE_THRESHOLD and not threat:
            print("Dog near human (NO THREAT)")

        prev_dog_center = dog_center
        prev_distance = distance

    else:
        prev_dog_center = None
        prev_distance = None

    # =========================
    # ALERT LOGIC
    # =========================

    if threat:
        threat_counter += 1
    else:
        threat_counter = max(0, threat_counter - 1)

    if (threat_counter >= THREAT_FRAMES_REQUIRED and
        time.time()-last_alert_time > COOLDOWN_SECONDS):

        print(f"\nALERT: DOG ATTACK THREAT at {datetime.now()}\n")

        try:
            make_call("Alert! Dog attack detected.")
        except Exception as e:
            print("Call error:", e)

        last_alert_time = time.time()
        threat_counter = 0

    # FPS
    fps = 1/(time.time()-fps_time)
    fps_time = time.time()

    cv2.putText(frame,f"FPS:{int(fps)}",(10,25),
                cv2.FONT_HERSHEY_SIMPLEX,0.7,(255,255,0),2)

    cv2.imshow("Dog Threat Detection",frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()