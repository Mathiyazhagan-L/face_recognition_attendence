import mysql.connector
import cv2
import pickle
import datetime
import face_recognition

class Session:




    def __init__(self, face_encodings_path, unknwon_face_store_location, face_location_model='hog', face_encoding_model = 'small', time_between_entry_exit=300):

        self.__face_encodings_pkl_path = face_encodings_path
        self.unknwon_face_store_location = unknwon_face_store_location
        
        self.face_location_model = face_location_model #'cnn' has better accuracy but uses GPU, 'hog' is faster with less accuracy uses cpu
        self.face_encoding_model = face_encoding_model #'large' model has better accuracy but is slower, 'small' model is faster

        with open(self.__face_encodings_pkl_path, 'rb') as file:
            loaded_data = pickle.load(file)

        # Pre-process encodings for efficient comparison
        self.__known_face_encodings = []
        self.__known_face_ids = []

        if isinstance(loaded_data, dict):
            for person_id, encodings_list in loaded_data.items():
                self.__known_face_encodings.extend(encodings_list)
                self.__known_face_ids.extend([person_id] * len(encodings_list))
        else:
            for person_data in loaded_data:
                person_id = person_data.get('id_name')
                encodings_dict = person_data.get('encodings', {})
                if person_id and encodings_dict:
                    encodings = list(encodings_dict.values())
                    self.__known_face_encodings.extend(encodings)
                    self.__known_face_ids.extend([person_id] * len(encodings))
        
        self.__connection = None
        self.__cursor = None

        self.__mysql_personnel_table = None
        self.__mysql_attendance_table = None
        self.__mysql_unknown_table = None

        self.__time_between_entries = time_between_entry_exit # in seconds

        self.__not_identified_face_encodings = []







    def get_current_date(self) -> str:
        """
        Get the current date and returns a string representing the current date in the format 'YYYY-MM-DD'.
        """
        current_date = datetime.date.today()
        return str(current_date)
    






    def get_current_time(self) -> str:
        '''Gets the current timestamp with seconds precision, converts it to string, and returns it'''
        return datetime.datetime.now().strftime('%H:%M:%S')
    






    def connect_mysql_database(self, server: str, username: str, password : str, database: str, personnel_table_name: str, attendance_table_name: str, mysql_unknown_name_table: str) -> tuple :
        '''Connects to a MySQL server and sets the table names for 3 required tables'''
        try:
            config = {
                "host": server,
                "user": username,
                "password": password,
                "database": database
            }

            self.__connection = mysql.connector.connect(**config)
            self.__cursor = self.__connection.cursor()
            
            self.__mysql_personnel_table = personnel_table_name
            self.__mysql_attendance_table = attendance_table_name
            self.__mysql_unknown_table = mysql_unknown_name_table
        
        except mysql.connector.Error as err:
            print(f"Couldn't connect to MySQL database server: {err}")
            # It's better to let the caller handle the exception than to exit.
            raise







    def initialize_attendance_today(self):
        '''Initializes attendance for the current date (only if it is not already initialized) with every individual as absent by default'''

        self.__cursor.execute(f"SELECT MAX(date) FROM {self.__mysql_attendance_table};")
        latest_date = self.__cursor.fetchone()[0]
        today_date_obj = datetime.date.today()

        if latest_date is None or latest_date != today_date_obj:
            # Use a more efficient INSERT ... SELECT statement to populate attendance for all personnel.
            insert_query = f"""
            INSERT INTO {self.__mysql_attendance_table} (student_id, university, date)
            SELECT student_id, university, %s
            FROM {self.__mysql_personnel_table};
            """
            self.__cursor.execute(insert_query, (self.get_current_date(),))
            self.__connection.commit()

    def checking_time_interval(self, time_interval_seconds: int, time_str: str):
        try:
            start_time = datetime.datetime.strptime(time_str, '%H:%M:%S')

            current_time = datetime.datetime.now().strftime('%H:%M:%S')
            current_time = datetime.datetime.strptime(current_time, '%H:%M:%S')

            time_difference = (current_time - start_time).total_seconds() # time interval in seconds

            if time_difference >= time_interval_seconds:
                return True
            else:
                return False

        except ValueError:
            # Handle invalid time strings
            print("Invalid time format. Please use 'HH:MM:SS' format.")
            return None








    def make_known_entry(self, student_id: int, student_university: str, date, time):
        self.__cursor.execute(f"SELECT entry_exit FROM {self.__mysql_attendance_table} WHERE student_id = %s AND university = %s AND date = %s", (int(student_id), student_university, date))
        result = self.__cursor.fetchone()

        # If no record exists for the student today, it means they were likely added
        # after the daily attendance initialization. Create a new record for them.
        if result is None:
            self.__cursor.execute(
                f"INSERT INTO {self.__mysql_attendance_table} (student_id, university, date, attendance, in_time, entry_exit) VALUES (%s, %s, %s, %s, %s, %s)",
                (student_id, student_university, date, 1, time, time)
            )
            self.__connection.commit()
            return

        entry_exit = result[0]

        if entry_exit is None:
            self.__cursor.execute(
                f"UPDATE {self.__mysql_attendance_table} SET attendance = 1, in_time = %s, entry_exit = %s WHERE student_id = %s AND university = %s AND date = %s",
                (time, time, student_id, student_university, date)
            )
            self.__connection.commit()
        else:
            last_entry = entry_exit.split(',')[-1]
            
            if self.checking_time_interval(self.__time_between_entries, last_entry): # Only execute if desired time interval in seconds have passed between last entry and now
                entry_exit = entry_exit + f',{time}'
                self.__cursor.execute(
                    f"UPDATE {self.__mysql_attendance_table} SET attendance = 1, entry_exit = %s WHERE student_id = %s AND university = %s AND date = %s",
                    (entry_exit, student_id, student_university, date)
                )
                self.__connection.commit()

    





    def make_unknown_entry(self, encoding, frame, date: str, in_time: str):

        def entry_into_db():
            # Insert a new record for the unknown person. The person_id will be auto-generated.
            self.__cursor.execute(
                f"INSERT INTO {self.__mysql_unknown_table} (date, in_time) VALUES (%s, %s)",
                (date, in_time)
            )
            self.__connection.commit()
            # Return the ID of the newly inserted row.
            return self.__cursor.lastrowid

        if len(self.__not_identified_face_encodings) == 0:
            self.__not_identified_face_encodings.append(encoding)
            
            person_count = entry_into_db()
                    
            cv2.imwrite(f'{self.unknwon_face_store_location}/{person_count}.jpg', frame)
            
        else:
            if True not in face_recognition.api.compare_faces(self.__not_identified_face_encodings, encoding):
                self.__not_identified_face_encodings.append(encoding)
                
                person_count = entry_into_db()
                    
                cv2.imwrite(f'{self.unknwon_face_store_location}/{person_count}.jpg', frame)







    def compare_faces(self, unknown_encoding, tolerance):
        """
        Compares an unknown face encoding against all pre-processed known encodings.
        Returns the ID of the first match, or None if no match is found.
        """
        matches = face_recognition.compare_faces(
            self.__known_face_encodings, unknown_encoding, tolerance=tolerance
        )

        if True in matches:
            first_match_index = matches.index(True)
            return self.__known_face_ids[first_match_index]
        
        return None

    def _preprocess_frame(self, frame, scale_frame: float):
        """Preprocesses a single frame for face recognition."""
        if frame.shape[2] == 4:
            frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
        if frame.dtype != 'uint8':
            frame = frame.astype('uint8')
        
        small_frame = cv2.resize(frame, (0, 0), fx=scale_frame, fy=scale_frame)
        rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        return small_frame, rgb_frame

    def _process_frame(self, frame, rgb_frame, tolerance: float, message_callback):
        """Processes a single frame to find and identify faces."""
        face_locations = face_recognition.face_locations(rgb_frame, model=self.face_location_model)
        unknown_face_encodings = face_recognition.face_encodings(rgb_frame, face_locations, model=self.face_encoding_model)
        
        identified_ids = []
        if not unknown_face_encodings:
            return [], [], False

        date = self.get_current_date()
        time = self.get_current_time()

        for unknown_face in unknown_face_encodings:
            id_str = self.compare_faces(unknown_face, tolerance=tolerance)
            
            if id_str is not None:
                parts = id_str.split('-')
                if len(parts) >= 2:
                    student_id, student_uni = parts[0], parts[1]
                    name_display = f"{parts[2]} {parts[3]}" if len(parts) == 4 else f"ID: {student_id}"
                else:
                    student_id, student_uni, name_display = id_str, "N/A", id_str

                self.make_known_entry(student_id, student_uni, date, time)
                if message_callback:
                    message_callback(f"Match found: {id_str}")
                    message_callback(f"{date} {time} - Attendance registered for {name_display}.")
            else:
                id_str = 'Unknown'
                self.make_unknown_entry(unknown_face, frame, date, time)
                if message_callback:
                    message_callback(f"{date} {time} - Unknown person detected.")
            
            identified_ids.append(id_str)
            
        return face_locations, identified_ids, True

    def _draw_annotations(self, frame, face_locations, identified_ids):
        """Draws face rectangles and names on the frame."""
        for (top, right, bottom, left), identity in zip(face_locations, identified_ids):
            cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
            label = "Known" if identity != "Unknown" else "Unknown"
            cv2.putText(frame, label, (left, top - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            cv2.putText(frame, identity, (left, bottom + 20), cv2.FONT_HERSHEY_DUPLEX, 0.5, (0, 255, 0), 1)
        return frame

    def start_session(self, camera_index=0, show_preview=True, scale_frame=0.77, desired_fps=2, tolerance=0.45, message_callback=None):
        cap = None
        try:
            cap = cv2.VideoCapture(camera_index)
            if not cap.isOpened():
                if message_callback:
                    message_callback(f"Error: Could not open camera with index {camera_index}.")
                return

            frame_delay = int(1000 / desired_fps)
            frame_count = 0
            max_frames = desired_fps * 20  # Run for 20 seconds max

            while True:
                ret, frame = cap.read()
                if not ret or frame is None:
                    if message_callback:
                        message_callback("Failed to capture frame from camera. Ending session.")
                    break

                try:
                    small_frame, rgb_frame = self._preprocess_frame(frame, scale_frame)
                except Exception as e:
                    if message_callback:
                        message_callback(f"Frame skipped due to error during conversion: {e}")
                    continue

                face_locations, identified_ids, processed_face = self._process_frame(
                    frame, rgb_frame, tolerance, message_callback
                )

                if show_preview:
                    annotated_frame = self._draw_annotations(small_frame, face_locations, identified_ids)
                    cv2.imshow('Attendance Session Started', annotated_frame)

                if processed_face:
                    if message_callback:
                        message_callback("Face processed, closing camera now.")
                    if show_preview:
                        cv2.waitKey(2000)  # Show final frame for 2 seconds
                    break  # Exit the loop to clean up and return

                if show_preview and (cv2.waitKey(frame_delay) & 0xFF == ord('q')):
                    break

                frame_count += 1
                if frame_count >= max_frames:
                    if message_callback:
                        message_callback("Max session time reached. Closing session.")
                    break

        except KeyboardInterrupt:
            pass  # Handle keyboard interrupt (e.g., for clean exit)

        finally:
            if cap is not None:
                cap.release()  # Release the camera
            cv2.destroyAllWindows()  # Close OpenCV windows
            # Always close the cursor before the connection
            if self.__cursor:
                self.__cursor.close()
            if self.__connection and self.__connection.is_connected():
                self.__connection.close()
            if message_callback:
                message_callback("Session finished and resources released.")
