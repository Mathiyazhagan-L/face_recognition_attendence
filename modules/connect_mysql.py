import mysql.connector

def connect_mysql_database(server: str, username: str, password : str) -> tuple :
    '''Connects to a MySQL server and returns a connection and cursor.'''
    try:
        config = {
            "host": server,
            "user": username,
            "password": password
        }

        connection = mysql.connector.connect(**config)
        cursor = connection.cursor()
        
        return connection, cursor
    
    except mysql.connector.Error as err:
        print(f"Error connecting to MySQL database: {err}")
        # Re-raising the exception is better than calling exit()
        # as it allows the caller to handle the error.
        raise
