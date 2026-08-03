import os
import face_recognition
import pickle
import dlib

# Dynamic path resolution
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# === CONFIG ===
USE_LANDMARKS = False  # Set True to extract dlib landmarks
PREDICTOR_PATH = os.path.join(BASE_DIR, 'shape_predictor_68_face_landmarks.dat')
DATASET_DIR = os.path.join(BASE_DIR, 'to_encode_faces')
OUTPUT_PATH = os.path.join(BASE_DIR, 'encodings', 'multiple_angles_faces_encodings.pkl')
IMAGE_EXTENSIONS = ('.jpg', '.jpeg', '.png')

# Ensure target output directory exists
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

# === INITIAL SETUP ===
pose_predictor_68_point = None
if USE_LANDMARKS:
    try:
        pose_predictor_68_point = dlib.shape_predictor(PREDICTOR_PATH)
        print(f"[INFO] Loaded shape predictor from: {PREDICTOR_PATH}")
    except RuntimeError as e:
        print(f"[ERROR] Could not load predictor. {e}")
        exit(1)

all_encodings = []

# === ENCODING LOOP ===
if not os.path.exists(DATASET_DIR):
    print(f"[ERROR] Dataset directory not found at: {DATASET_DIR}")
    exit(1)

for person_dir in os.listdir(DATASET_DIR):
    person_path = os.path.join(DATASET_DIR, person_dir)
    if not os.path.isdir(person_path):
        continue

    print(f"\n[INFO] Processing: {person_dir}")
    person_encodings = {'id_name': person_dir, 'encodings': {}}

    for img_file in os.listdir(person_path):
        if not img_file.lower().endswith(IMAGE_EXTENSIONS):
            continue

        img_path = os.path.join(person_path, img_file)

        try:
            image = face_recognition.load_image_file(img_path)
            face_locations = face_recognition.face_locations(image)

            if len(face_locations) != 1:
                print(f"[WARNING] {img_file}: Expected 1 face, found {len(face_locations)}. Skipping.")
                continue

            encoding = face_recognition.face_encodings(image, face_locations)[0]
            angle = os.path.splitext(img_file)[0]
            person_encodings['encodings'][angle] = encoding

            if USE_LANDMARKS and pose_predictor_68_point:
                dlib_rect = dlib.rectangle(*face_locations[0])
                shape = pose_predictor_68_point(image, dlib_rect)

            print(f"[OK] Encoded: {img_file}")

        except Exception as e:
            print(f"[ERROR] Failed to process {img_file}: {e}")
            continue

    if person_encodings['encodings']:
        all_encodings.append(person_encodings)

# === SAVE OUTPUT ===
with open(OUTPUT_PATH, 'wb') as f:
    pickle.dump(all_encodings, f)

print(f"\n✅ [DONE] Encodings saved to: {OUTPUT_PATH}")
