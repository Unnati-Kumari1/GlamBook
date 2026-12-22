from database import get_connection

email = input("Enter registered email: ").strip().lower()

with get_connection() as conn:

    user = conn.execute(
        """
        SELECT id, name, email, role
        FROM users
        WHERE LOWER(email) = ?
        """,
        (email,)
    ).fetchone()

    if user:
        print("\nUSER FOUND")
        print("ID:", user["id"])
        print("Name:", user["name"])
        print("Email:", user["email"])
        print("Role:", user["role"])

    else:
        print("\nUSER NOT FOUND IN THIS DATABASE")