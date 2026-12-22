import sqlite3
import hashlib
from getpass import getpass
from database import get_connection

print("\n===== GlamBook Admin Account Setup =====")

name = input("Enter Admin Name: ").strip()
email = input("Enter Admin Email: ").strip().lower()
password = getpass("Create Admin Password: ")

if not name or not email or len(password) < 8:
    print("Please enter valid details. Password must be 8+ characters.")
else:
    hashed_password = hashlib.sha256(
        password.encode()
    ).hexdigest()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO users (name, email, password, role)
            VALUES (?, ?, ?, 'admin')
        """, (name, email, hashed_password))

        conn.commit()
        print("Admin account created successfully!")

    except sqlite3.IntegrityError:
        print("This email is already registered.")

    finally:
        conn.close()
