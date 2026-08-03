import os
import argparse
from modules.parse_config import parse_config_file
from modules.connect_mysql import connect_mysql_database
from modules.setup_msql import setup_mysql_db
from modules.populate_personnel_table import make_personnel_entry
from modules.face_recognition_attendance import Session

# --- Constants ---
# Use os.path.join for cross-platform compatibility
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORED_FACE_ENCODINGS_PATH = os.path.join(BASE_DIR, 'encodings', 'multiple_angles_faces_encodings.pkl')
CONFIG_FILE_PATH = os.path.join(BASE_DIR, 'config.json')
UNKNOWN_FACE_STORE_LOCATION = os.path.join(BASE_DIR, 'unidentified_faces')


def initial_setup(config):
    """
    Connects to the database, sets up tables, and populates the personnel table.
    This function manages its own database connection.
    """
    connection = None
    cursor = None
    try:
        # Creating MySQL connection and cursor
        connection, cursor = connect_mysql_database(config['server'], config['username'], config['password'])

        # Setting up MySQL Server database
        setup_mysql_db(cursor, config['database'], config['personnel_table_name'], config['attendance_table_name'], config['mysql_unknown_name_table'])

        # Populating personnel table
        make_personnel_entry(
            pickle_encodings_path=STORED_FACE_ENCODINGS_PATH,
            connection=connection,
            cursor=cursor,
            database_name=config['database'],
            personnel_table_name=config['personnel_table_name']
        )
        print("Initial database setup and personnel population complete.")
    finally:
        # Ensure connection and cursor are closed
        if cursor:
            cursor.close()
        if connection:
            connection.close()
        print("Initial setup database connection closed.")

def run_attendance_session(config):
    """
    Initializes and starts the main attendance session.
    """
    # Setting up session
    session = Session(
        face_encodings_path=STORED_FACE_ENCODINGS_PATH,
        unknwon_face_store_location=UNKNOWN_FACE_STORE_LOCATION,
        face_location_model='hog',  # 'cnn' is more accurate but needs GPU, 'hog' is faster on CPU
        face_encoding_model='small',  # 'large' is more accurate but slower
        time_between_entry_exit=3
    )

    # The Session object manages its own connection based on the provided config
    session.connect_mysql_database(
        server=config['server'],
        username=config['username'],
        password=config['password'],
        database=config['database'],
        personnel_table_name=config['personnel_table_name'],
        attendance_table_name=config['attendance_table_name'],
        mysql_unknown_name_table=config['mysql_unknown_name_table']
    )

    # Initialize attendance for the day
    session.initialize_attendance_today()

    # Start the recognition and attendance marking process
    print("Starting attendance session...")
    session.start_session(
        camera_index=0,
        show_preview=True,
        scale_frame=0.77,
        desired_fps=2,
        tolerance=0.45,
        message_callback=print
    )

def main():
    """Main function to run the attendance system."""
    parser = argparse.ArgumentParser(
        description="Face Recognition Attendance System. Use --setup for first-time initialization, and --run to start the attendance session.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument('--setup', action='store_true', help='Run the initial database and table setup.')
    parser.add_argument('--run', action='store_true', help='Run the main attendance session.')
    args = parser.parse_args()

    try:
        config = parse_config_file(CONFIG_FILE_PATH)
    except FileNotFoundError:
        print(f"Error: Configuration file not found at '{CONFIG_FILE_PATH}'")
        return
    except Exception as e:
        print(f"Error parsing configuration file: {e}")
        return

    # If no arguments are given, print help and exit.
    if not args.setup and not args.run:
        parser.print_help()
        print("\nPlease specify a mode: --setup or --run")
        return

    if args.setup:
        print("--- Running Initial Setup ---")
        initial_setup(config)
        print("--- Initial Setup Complete ---")

    if args.run:
        print("\n--- Starting Attendance Session ---")
        run_attendance_session(config)

if __name__ == "__main__":
    main()
