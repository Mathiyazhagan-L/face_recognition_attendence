# 📸 Real-Time Face Recognition Attendance System

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-2.x-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.x-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](https://www.mysql.com/)
[![License](https://img.shields.io/badge/License-MIT-green.style=for-the-badge)](LICENSE)

An intelligent, real-time facial recognition attendance management system built with Python, OpenCV, `dlib`, `face_recognition`, Flask, and MySQL.

The system captures live camera feeds, recognizes enrolled personnel across multiple facial angles, displays their name on screen, and automatically marks their status as **Present (`1`)** in the MySQL database.

<p align="center">
  <img src="ui.png" alt="Real-Time Face Recognition Web UI Interface" width="100%">
</p>

---

## ✨ Features

- 🎥 **Real-Time Camera Scanner**: Scans face live via webcam, highlights face with bounding box overlay, displays student name, and confirms attendance status.
- ⚡ **Automated Database Attendance**: Automatically inserts date, timestamp, and marks personnel as **Present** in MySQL `attendance` table.
- 🌐 **Modern Web UI Dashboard**: Responsive dark-mode glassmorphic interface built with Flask, HTML5, and CSS3.
- 📐 **Multi-Angle Face Encoding**: Processes face images from multiple orientations (front, up, down, left, right) for high accuracy.
- 🚨 **Security & Unknown Detection**: Identifies unregistered faces, logs snapshot evidence in `unidentified_faces/`, and records security alerts.
- 💻 **CLI & Web Execution**: Run via lightweight command-line interface (`start.py`) or full web application (`webapp.py`).

---

## 🏗️ System Architecture

```mermaid
graph TD;
    A[Webcam / Camera Feed] --> B[Face Location & Landmark Detection];
    B --> C[Generate 128-d Face Encodings];
    C --> D[Compare against Stored Encodings .pkl];
    D -- Match Found --> E[Extract Student ID & Name];
    E --> F[Update MySQL Attendance Table: Status = PRESENT];
    E --> G[Display Recognized Name & Green Box on Web UI];
    D -- No Match --> H[Log Unknown Face Snapshot];
    H --> I[Display Unknown Face Warning & Red Box];
```

---

## 📁 Repository Structure

```text
face-recognition-attendance-system/
├── encodings/
│   └── multiple_angles_faces_encodings.pkl   # Serialized 128-d face encodings
├── modules/
│   ├── connect_mysql.py                       # MySQL database connection helper
│   ├── face_recognition_attendance.py         # Main Session engine & database logic
│   ├── parse_config.py                        # Config JSON loader
│   ├── populate_personnel_table.py            # Pre-populates database personnel table
│   └── setup_msql.py                          # Database & tables initialization
├── templates/
│   ├── base.html                              # Base dark-mode glassmorphic template
│   ├── home.html                              # Main dashboard home page
│   ├── attendance.html                        # Live camera scanner & real-time UI
│   └── register.html                          # Personnel enrollment form
├── to_encode_faces/                           # Image dataset sorted by person ID
├── shape_predictor_68_face_landmarks.dat      # Dlib 68-point landmark predictor
├── config.json                                # MySQL connection configuration
├── encode_faces.py                            # Dataset encoding generator script
├── start.py                                   # Command-Line Interface starter
├── webapp.py                                  # Flask Web Application starter
├── requirements.txt                           # Python dependency manifest
└── README.md                                  # Documentation
```

---

## 🛠️ Prerequisites & Installation

### Prerequisites
- **Python 3.9+**
- **MySQL Server** (Running locally or on host IP)
- **Webcam** (Built-in or USB camera)

### 1. Clone the Repository
```bash
git clone https://github.com/AbhashChamlingRai/face-recognition-attendance-system.git
cd face-recognition-attendance-system
```

### 2. Create and Activate Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

> **Note on Dlib**: If `dlib` fails to install via pip on Windows, install CMake first or download pre-compiled wheel files from [Dlib Releases](https://github.com/sachadee/Dlib/).

---

## ⚙️ Configuration

Edit `config.json` in the root folder with your MySQL database credentials:

```json
{
    "server": "127.0.0.1",
    "username": "root",
    "password": "YOUR_MYSQL_PASSWORD",
    "database": "attendance_db",
    "personnel_table_name": "personnel",
    "attendance_table_name": "attendance",
    "mysql_unknown_name_table": "unknown_faces"
}
```

---

## 🚀 How to Run

### Option 1: Run Web UI Dashboard (Recommended)

Start the Flask web app:
```bash
python webapp.py
```
Open your browser and navigate to:
```text
http://127.0.0.1:5000
```
- Click **Live Scanner** to start live face recognition.
- As your face is scanned, your name will be displayed on screen, and your status will automatically be logged as **Present** in the database.

---

### Option 2: Run via CLI

1. **Initial Database Setup (First run only)**:
   ```bash
   python start.py --setup
   ```
2. **Start Attendance Session**:
   ```bash
   python start.py --run
   ```

---

## 📝 Personnel Enrollment

To add new individuals to the face recognition database:

1. **Via Web Interface**:
   - Go to `http://127.0.0.1:5000/register`.
   - Fill in Student ID, University, First Name, Last Name, and upload a face photo.

2. **Via Image Folder**:
   - Create a subfolder inside `to_encode_faces/` in the format:
     ```text
     to_encode_faces/<student_id>-<university>-<first_name>-<last_name>/
     ├── front.jpg
     ├── left.jpg
     └── right.jpg
     ```
   - Run the encoding generator:
     ```bash
     python encode_faces.py
     ```

---

## 🧪 Running Unit Tests

Run the test suite using `unittest`:
```bash
python -m unittest discover tests
```

---

## 📄 License
Distributed under the MIT License. See `LICENSE` for details.
