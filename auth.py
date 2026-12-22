import hashlib
import hmac
import os
import re
import streamlit as st

from database import get_connection


# ==================================================
# PASSWORD HASHING
# ==================================================

def hash_password(password):
    """Create a secure PBKDF2 password hash."""

    salt = os.urandom(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        180000
    )

    return (
        "pbkdf2_sha256$180000$"
        + salt.hex()
        + "$"
        + digest.hex()
    )


# ==================================================
# PASSWORD VERIFICATION
# ==================================================

def verify_password(password, stored):
    """Verify new and legacy password formats."""

    if not stored:
        return False

    # New PBKDF2 format
    try:
        parts = stored.split("$")

        if len(parts) == 4 and parts[0] in (
            "pbkdf2_sha256",
            "pbkdf2"
        ):
            _, iterations, salt_hex, digest_hex = parts

            digest = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes.fromhex(salt_hex),
                int(iterations)
            )

            return hmac.compare_digest(
                digest.hex(),
                digest_hex
            )

    except (ValueError, TypeError):
        return False

    # Legacy SHA256 format
    old_hash = hashlib.sha256(
        password.encode("utf-8")
    ).hexdigest()

    if len(stored) == 64 and re.fullmatch(
        r"[0-9a-fA-F]{64}", stored
    ):
        return hmac.compare_digest(
            old_hash.lower(),
            stored.lower()
        )

    # Legacy SHA256 with prefix
    if stored.startswith("sha256$"):
        saved_hash = stored.split("$", 1)[1]

        return hmac.compare_digest(
            old_hash,
            saved_hash.lower()
        )

    # Legacy plain-text compatibility
    return hmac.compare_digest(password, stored)


# ==================================================
# REGISTER CUSTOMER / OWNER
# ==================================================

def register_user(name, email, password, role):

    name = name.strip()
    email = email.strip().lower()

    if role not in ("customer", "owner"):
        return False, "Invalid account type."

    if not name or not email or not password:
        return False, "Please fill all required fields."

    if len(password) < 6:
        return False, "Password must contain at least 6 characters."

    try:
        with get_connection() as conn:

            existing_user = conn.execute(
                """
                SELECT id
                FROM users
                WHERE LOWER(email) = LOWER(?)
                """,
                (email,)
            ).fetchone()

            if existing_user:
                return False, "This email is already registered."

            conn.execute(
                """
                INSERT INTO users (
                    name,
                    email,
                    password,
                    role
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    name,
                    email,
                    hash_password(password),
                    role
                )
            )

            conn.commit()

        return True, "Account created successfully."

    except Exception as error:
        return False, str(error)


# ==================================================
# LOGIN CUSTOMER / OWNER / ADMIN
# ==================================================

def login_user(email, password):

    email = email.strip().lower()

    if not email or not password:
        return None

    try:
        with get_connection() as conn:

            user = conn.execute(
                """
                SELECT
                    id,
                    name,
                    email,
                    password,
                    role
                FROM users
                WHERE LOWER(email) = LOWER(?)
                """,
                (email,)
            ).fetchone()

            if not user:
                return None

            stored_password = user["password"]

            if not verify_password(
                password,
                stored_password
            ):
                return None

            # Upgrade old password hashes after successful login.
            if not stored_password.startswith(
                ("pbkdf2_sha256$", "pbkdf2$")
            ):
                conn.execute(
                    """
                    UPDATE users
                    SET password = ?
                    WHERE id = ?
                    """,
                    (
                        hash_password(password),
                        user["id"]
                    )
                )

                conn.commit()

            return {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"]
            }

    except Exception as error:
        print("Login error:", error)
        return None


# ==================================================
# CURRENT USER
# ==================================================

def current_user():

    user = st.session_state.get("user")

    if isinstance(user, dict):
        return user

    return None


# ==================================================
# ROLE-BASED ACCESS CONTROL
# ==================================================

def require_role(*roles):

    user = current_user()

    if not user:
        st.error("Please login first.")
        st.stop()

    if user.get("role") not in roles:
        st.error(
            "Access denied. You are not authorized to view this page."
        )
        st.stop()

    return user


# ==================================================
# LOGOUT
# ==================================================

def logout_user():

    keys_to_clear = [
        "user",
        "logged_in",
        "customer_id",
        "owner_id",
        "owner_name",
        "admin_id"
    ]

    for key in keys_to_clear:
        st.session_state.pop(key, None)