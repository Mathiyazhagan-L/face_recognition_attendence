import mysql.connector
import os
import pickle

def make_personnel_entry(pickle_encodings_path, connection, cursor, database_name, personnel_table_name):
    try:
        if os.path.exists(pickle_encodings_path):

            with open(pickle_encodings_path, "rb") as file:
                loaded_data = pickle.load(file)

                # Using given databse
                cursor.execute(f"""
                USE {database_name};
                """)

                # Determine the keys to iterate over based on the data structure
                keys_to_process = []
                if isinstance(loaded_data, dict):
                    keys_to_process = loaded_data.keys()
                elif isinstance(loaded_data, list):
                    keys_to_process = [item.get('id_name') for item in loaded_data if 'id_name' in item]
                else:
                    print(f"[ERROR] Encodings file at {pickle_encodings_path} has an unknown format.")
                    return

                for key in keys_to_process:
                    try:
                        id, university, first_name, last_name = key.split("-")
                    except (ValueError, AttributeError):
                        print(f"[WARNING] Skipping entry for '{key}'. It does not follow the required 'ID-University-FirstName-LastName' format.")
                        continue # Skip to the next key

                    # Use placeholders to prevent SQL injection
                    query = f"SELECT * FROM {personnel_table_name} WHERE student_id = %s"
                    cursor.execute(query, (id,))
                    existing_data = cursor.fetchone()

                    if existing_data:
                        # This can be noisy, so it's often better to only print when changes are made.
                        # print(f"Data with ID {id} already exists. Skipping insertion.")
                        pass
                    else:
                        # Use placeholders to prevent SQL injection
                        insert_query = f"INSERT INTO {personnel_table_name} (student_id, university, first_name, last_name) VALUES (%s, %s, %s, %s)"
                        values = (id, university, first_name, last_name)
                        cursor.execute(insert_query, values)
                        print(f"Successfully inserted data for ID {id} ({first_name} {last_name}).")
            connection.commit()
            print("Personnel table population complete.")

        else:
            print("No encodings found. Please run validateData_generator for generating encoding first")

    except mysql.connector.Error as err:
        print(f"Error: {err}")
