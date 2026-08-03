import unittest
import sys
import os
import numpy as np

# Add the parent directory to sys.path to import modules
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.face_recognition_attendance import Session
from modules.parse_config import parse_config_file

class TestFaceRecognitionAttendance(unittest.TestCase):

    def setUp(self):
        config = parse_config_file('./face-recognition-attendance-system-main/config.json')
        self.session = Session(
            face_encodings_path='./face-recognition-attendance-system-main/encodings/multiple_angles_faces_encodings',
            unknwon_face_store_location='./face-recognition-attendance-system-main/unidentified_faces'
        )
        self.session.connect_mysql_database(
            server=config.get('server'),
            username=config.get('username'),
            password=config.get('password'),
            database=config.get('database'),
            personnel_table_name=config.get('personnel_table_name'),
            attendance_table_name=config.get('attendance_table_name'),
            mysql_unknown_name_table=config.get('mysql_unknown_name_table')
        )

    def test_get_current_date(self):
        date_str = self.session.get_current_date()
        self.assertRegex(date_str, r'^\d{4}-\d{2}-\d{2}$')

    def test_get_current_time(self):
        time_str = self.session.get_current_time()
        self.assertRegex(time_str, r'^\d{2}:\d{2}:\d{2}$')

    def test_compare_faces_no_match(self):
        # Provide dummy encoding that won't match
        dummy_encoding = np.array([0.0] * 128)
        result = self.session.compare_faces(dummy_encoding, tolerance=0.6)
        self.assertIsNone(result)

if __name__ == '__main__':
    unittest.main()
