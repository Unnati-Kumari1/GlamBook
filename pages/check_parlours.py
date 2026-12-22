import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from database import get_connection

with get_connection() as conn:
    rows = conn.execute("""
        SELECT
            id,
            name,
            city,
            status,
            is_verified
        FROM parlours
        ORDER BY id DESC
    """).fetchall()

    print("\n--- REGISTERED PARLOURS ---")

    for row in rows:
        print(dict(row))
