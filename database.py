import sqlite3
from pathlib import Path


# ==================================================
# DATABASE CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "glambook.db"


# ==================================================
# DATABASE CONNECTION
# ==================================================

def get_connection():
    conn = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


# ==================================================
# SAFE DATABASE MIGRATION
# ==================================================

def add_column_if_missing(cursor, table, column, definition):
    """Add a column only when it does not already exist."""
    existing_columns = {
        row["name"]
        for row in cursor.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()
    }

    if column not in existing_columns:
        cursor.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )
        print(f"Added column: {table}.{column}")


# ==================================================
# INITIALIZE DATABASE
# ==================================================

def initialize_db():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        # ------------------------------------------
        # 1. USERS TABLE
        # ------------------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
                    CHECK(role IN ('customer', 'owner', 'admin')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ------------------------------------------
        # 2. PARLOURS TABLE
        # ------------------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS parlours (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                owner_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                address TEXT NOT NULL,
                city TEXT NOT NULL,
                phone TEXT,
                description TEXT,
                image_path TEXT,
                is_verified INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(owner_id) REFERENCES users(id)
            )
        """)

        # ------------------------------------------
        # 3. SERVICES TABLE
        # ------------------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS services (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parlour_id INTEGER NOT NULL,
                service_name TEXT NOT NULL,
                category TEXT,
                price REAL NOT NULL,
                duration INTEGER NOT NULL,
                description TEXT,
                image_path TEXT,
                is_available INTEGER DEFAULT 1,
                FOREIGN KEY(parlour_id) REFERENCES parlours(id)
            )
        """)

        # ------------------------------------------
        # 4. BOOKINGS TABLE
        # ------------------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                parlour_id INTEGER NOT NULL,
                service_id INTEGER NOT NULL,
                booking_date TEXT NOT NULL,
                booking_time TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(customer_id) REFERENCES users(id),
                FOREIGN KEY(parlour_id) REFERENCES parlours(id),
                FOREIGN KEY(service_id) REFERENCES services(id)
            )
        """)

        # ------------------------------------------
        # 5. CUSTOMER FEEDBACK TABLE
        # ------------------------------------------
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                parlour_id INTEGER NOT NULL,
                booking_id INTEGER UNIQUE,
                rating INTEGER NOT NULL
                    CHECK(rating BETWEEN 1 AND 5),
                review TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(customer_id) REFERENCES users(id),
                FOREIGN KEY(parlour_id) REFERENCES parlours(id),
                FOREIGN KEY(booking_id) REFERENCES bookings(id)
            )
        """)

        # ------------------------------------------
        # 6. MIGRATE EXISTING DATABASES
        # ------------------------------------------
        add_column_if_missing(
            cursor, "parlours", "image_path", "TEXT"
        )
        add_column_if_missing(
            cursor, "parlours", "status", "TEXT DEFAULT 'pending'"
        )
        add_column_if_missing(
            cursor, "parlours", "is_verified", "INTEGER DEFAULT 0"
        )

        add_column_if_missing(
            cursor, "services", "image_path", "TEXT"
        )

        add_column_if_missing(
            cursor, "bookings", "status", "TEXT DEFAULT 'pending'"
        )

        # Keep previously verified parlours approved.
        cursor.execute("""
            UPDATE parlours
            SET status = 'approved'
            WHERE is_verified = 1
              AND (status IS NULL OR status = 'pending')
        """)

        # ------------------------------------------
        # 7. DOUBLE-BOOKING PREVENTION
        # ------------------------------------------
        # If an older database already contains duplicate active
        # slots, this index creation can fail. Resolve those records
        # before creating the index rather than deleting bookings.
        cursor.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS unique_parlour_slot
            ON bookings (parlour_id, booking_date, booking_time)
            WHERE LOWER(status) IN ('pending', 'confirmed')
        """)

        # ------------------------------------------
        # 8. PERFORMANCE INDEXES
        # ------------------------------------------
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_parlour_city
            ON parlours(city)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_parlour_owner
            ON parlours(owner_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_service_parlour
            ON services(parlour_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_service_category
            ON services(category)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_booking_customer
            ON bookings(customer_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_booking_parlour_date
            ON bookings(parlour_id, booking_date)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_booking_status
            ON bookings(status)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_feedback_parlour
            ON feedback(parlour_id)
        """)

        conn.commit()

        print("====================================")
        print("GlamBook database initialized!")
        print("Users, parlours, services and bookings checked.")
        print("Image upload columns checked.")
        print("Feedback table checked.")
        print("Database migration completed.")
        print("====================================")

    except sqlite3.Error as error:
        conn.rollback()
        print("Database initialization error:", error)
        raise

    finally:
        conn.close()


# ==================================================
# RUN DATABASE INITIALIZATION
# ==================================================

if __name__ == "__main__":
    initialize_db()
