from flask import Flask, render_template, request, redirect, url_for, flash, Response
import os
import cv2
import face_recognition
import pickle
import queue
import time
from modules.face_recognition_attendance import Session
from modules.parse_config import parse_config_file

app = Flask(__name__)
app.secret_key = 'face_attendance_secure_secret_key'

# Dynamic base directory resolution
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
config_path = os.path.join(BASE_DIR, 'config.json')
config = parse_config_file(config_path)

# Paths
ENCODINGS_PATH = os.path.join(BASE_DIR, 'encodings', 'multiple_angles_faces_encodings.pkl')
UNKNOWN_FACE_STORE_LOCATION = os.path.join(BASE_DIR, 'unidentified_faces')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'to_encode_faces')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(UNKNOWN_FACE_STORE_LOCATION, exist_ok=True)

# Initialize Session for attendance
attendance_session = Session(
    face_encodings_path=ENCODINGS_PATH,
    unknwon_face_store_location=UNKNOWN_FACE_STORE_LOCATION,
    face_location_model='hog',
    face_encoding_model='small',
    time_between_entry_exit=3
)

# Connect to database if credentials provided
db_connected = False
try:
    attendance_session.connect_mysql_database(
        server=config.get('server'),
        username=config.get('username'),
        password=config.get('password'),
        database=config.get('database'),
        personnel_table_name=config.get('personnel_table_name'),
        attendance_table_name=config.get('attendance_table_name'),
        mysql_unknown_name_table=config.get('mysql_unknown_name_table')
    )
    attendance_session.initialize_attendance_today()
    db_connected = True
    print("[INFO] MySQL Database successfully connected and initialized.")
except Exception as e:
    print(f"[WARNING] Database connection failed: {e}. Session will run in standalone mode.")

message_queue = queue.Queue()

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        university = request.form.get('university')
        first_name = request.form.get('first_name')
        last_name = request.form.get('last_name')
        file = request.files.get('face_image')

        if not all([student_id, university, first_name, last_name, file]):
            flash('Please fill all fields and upload an image.')
            return redirect(request.url)

        person_folder_name = f"{student_id}-{university}-{first_name.upper()}-{last_name.upper()}"
        user_folder = os.path.join(UPLOAD_FOLDER, person_folder_name)
        os.makedirs(user_folder, exist_ok=True)
        image_path = os.path.join(user_folder, file.filename)
        file.save(image_path)

        try:
            image = face_recognition.load_image_file(image_path)
            if image.ndim != 3 or image.shape[2] != 3:
                flash(f'Unsupported image format for file: {file.filename}. Please upload an RGB image.')
                return redirect(request.url)

            encodings = face_recognition.face_encodings(image)
            if len(encodings) == 0:
                flash('No face detected in the image. Please upload a clear face image.')
                return redirect(request.url)
            encoding = encodings[0]

        except Exception as e:
            flash(f'Error processing image file: {file.filename}. Error: {str(e)}')
            return redirect(request.url)

        # Load existing encodings
        if os.path.exists(ENCODINGS_PATH):
            with open(ENCODINGS_PATH, 'rb') as f:
                data = pickle.load(f)
        else:
            data = {}

        # Update encodings data structure
        if isinstance(data, dict):
            if person_folder_name in data:
                data[person_folder_name].append(encoding)
            else:
                data[person_folder_name] = [encoding]
        else:
            new_data = {}
            for person in data:
                pid = person.get('id_name')
                encs = person.get('encodings', {})
                if pid:
                    new_data[pid] = list(encs.values())
            if person_folder_name in new_data:
                new_data[person_folder_name].append(encoding)
            else:
                new_data[person_folder_name] = [encoding]
            data = new_data

        with open(ENCODINGS_PATH, 'wb') as f:
            pickle.dump(data, f)

        flash(f'Registration successful for {first_name} {last_name}! Face encoding saved.')
        return redirect(url_for('home'))

    return render_template('register.html')

def gen_frames():
    cap = cv2.VideoCapture(0)
    last_log_time = {}

    try:
        while True:
            success, frame = cap.read()
            if not success:
                print("[ERROR] Failed to capture frame from camera.")
                time.sleep(0.1)
                continue

            # Resize frame for faster real-time processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
            rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            face_locations = face_recognition.face_locations(rgb_frame, model=attendance_session.face_location_model)
            face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                matched_id = attendance_session.compare_faces(face_encoding, tolerance=0.45)
                
                # Scale face bounding box back to original frame size
                top *= 2
                right *= 2
                bottom *= 2
                left *= 2

                if matched_id is not None:
                    try:
                        parts = matched_id.split('-')
                        if len(parts) >= 4:
                            student_id, student_uni, first_name, last_name = parts[0], parts[1], parts[2], parts[3]
                            full_name = f"{first_name.capitalize()} {last_name.capitalize()}"
                        else:
                            student_id, student_uni = parts[0], parts[1]
                            full_name = matched_id

                        # Mark attendance in database if connected
                        if db_connected:
                            attendance_session.make_known_entry(
                                student_id, 
                                student_uni, 
                                attendance_session.get_current_date(), 
                                attendance_session.get_current_time()
                            )

                        current_now = time.time()
                        if matched_id not in last_log_time or (current_now - last_log_time[matched_id]) > 4:
                            message_queue.put(f"Attendance registered successfully for {full_name}.")
                            last_log_time[matched_id] = current_now

                        # Draw green bounding box & name tag
                        cv2.rectangle(frame, (left, top), (right, bottom), (16, 185, 129), 2)
                        cv2.rectangle(frame, (left, bottom - 30), (right, bottom), (16, 185, 129), cv2.FILLED)
                        cv2.putText(frame, f"{full_name} (Present)", (left + 6, bottom - 8), 
                                    cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)

                    except Exception as e:
                        print(f"[ERROR] Error processing matched face: {e}")
                else:
                    # Draw red bounding box for unknown faces
                    cv2.rectangle(frame, (left, top), (right, bottom), (239, 68, 68), 2)
                    cv2.rectangle(frame, (left, bottom - 30), (right, bottom), (239, 68, 68), cv2.FILLED)
                    cv2.putText(frame, "Unknown Face", (left + 6, bottom - 8), 
                                cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)

                    current_now = time.time()
                    if 'unknown' not in last_log_time or (current_now - last_log_time['unknown']) > 5:
                        if db_connected:
                            attendance_session.make_unknown_entry(
                                face_encoding, frame, 
                                attendance_session.get_current_date(), 
                                attendance_session.get_current_time()
                            )
                        message_queue.put("Unknown face detected, not registered.")
                        last_log_time['unknown'] = current_now

            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    finally:
        cap.release()

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/attendance_messages')
def attendance_messages():
    def event_stream():
        while True:
            message = message_queue.get()
            yield f"data: {message}\n\n"
    return Response(event_stream(), mimetype="text/event-stream")

@app.route('/attendance')
def attendance():
    return render_template('attendance.html')

if __name__ == '__main__':
    app.run(debug=True, port=5000)
