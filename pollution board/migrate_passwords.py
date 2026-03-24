import mysql.connector
from flask_bcrypt import Bcrypt
from flask import Flask

app = Flask(__name__)
bcrypt = Bcrypt(app)

def get_db_connection():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='D@ta12Crud',
        database='pollution_monitoring'
    )

def migrate_passwords():
    print("Starting password migration...")
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Check all users
        cursor.execute("SELECT user_id, password FROM Users")
        users = cursor.fetchall()
        
        migrated_count = 0
        for user in users:
            # If the password doesn't look like a bcrypt hash (starts with $2b$ or $2a$)
            if not user['password'].startswith('$2b$') and not user['password'].startswith('$2a$'):
                print(f"Hashing password for user_id: {user['user_id']}")
                hashed_pw = bcrypt.generate_password_hash(user['password']).decode('utf-8')
                
                # Update user record
                update_cursor = conn.cursor()
                update_cursor.execute("UPDATE Users SET password = %s WHERE user_id = %s", 
                                    (hashed_pw, user['user_id']))
                conn.commit()
                update_cursor.close()
                migrated_count += 1
                
        print(f"Migration complete. {migrated_count} passwords hashed.")
    except Exception as e:
        print(f"Error during migration: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    with app.app_context():
        migrate_passwords()
