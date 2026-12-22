import re
import sqlite3
from pathlib import Path
from datetime import date, datetime, timedelta
from functools import lru_cache

from langchain_ollama import ChatOllama

MODEL_NAME = "llama3.1"
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "glambook.db"

SYSTEM_PROMPT = """
You are GlamBook Beauty Assistant. Help only with GlamBook, parlours,
salons, beauty services, hair care, skin care, facial, waxing, threading,
makeup, nail care, spa, and appointment booking.

Customers may speak or type in English, Hindi (Devanagari), or Hinglish
(Roman Hindi). Understand natural Hinglish sentences, spelling variations,
and transliterated words even when they do not contain English beauty
keywords. Examples: "mujhe facial karwana hai", "mere face pe pimples hain",
"baal trim karne hain", "parlour kahan milega", "party ke liye makeup chahiye",
"waxing ka rate kya hai", and "booking kaise karu". Reply naturally in the
same language/style used by the customer. For example, if the customer asks
"मुझे फेशियल करना है" or "mujhe facial karwana hai", understand that they
want help with facial service and respond helpfully in Hindi/Hinglish.

Use supplied database information as the only source for actual parlour
names, services, prices, durations, and availability. Never invent these
details, booking slots, booking status, or app features.
The floating chat assistant can guide customers through booking when they
explicitly request help. A booking is only created after the customer
reviews the summary and explicitly confirms it.
Politely reject unrelated questions, but do not reject a beauty-related
question merely because it is written in Hindi or Devanagari.
"""

BEAUTY_KEYWORDS = [
    "beauty", "parlour", "parlor", "salon", "facial", "hair",
    "haircut", "hair cut", "hair spa", "waxing", "threading",
    "makeup", "bridal", "nail", "spa", "skincare", "skin care",
    "eyebrow", "eyebrows", "manicure", "pedicure", "booking",
    "book", "appointment", "glambook", "service", "services",
    "price", "prices", "rate", "rates", "daam", "keemat",
    "baal", "chehra", "twacha", "dulhan", "available", "nearby",
    "help", "karna", "karwa", "seekh", "nahi aa", "samajh",
    "फेशियल", "फेसियल", "बाल", "बाल कट", "हेयर", "हेयरकट",
    "हेयर स्पा", "वैक्सिंग", "थ्रेडिंग", "मेकअप", "दुल्हन",
    "नाखून", "नेल", "पार्लर", "ब्यूटी", "सुंदरता", "त्वचा",
    "चेहरा", "स्किन", "मसाज", "बुकिंग", "बुक", "अपॉइंटमेंट",
    "सेवा", "सर्विस", "कीमत", "दाम", "रेट", "कितना", "कितने",
    "करवाना", "करना है", "चाहिए", "मदद", "बताना",
    "mujhe", "mere", "mera", "meri", "mere ko", "mujhko",
    "karwana", "karwani", "karvana", "karwane", "karwana hai", "karwani hai",
    "karna hai", "karna h", "chahiye", "chahie", "chaahiye",
    "kaise karu", "kaise karoon", "kaise kare", "kaise karte",
    "batao", "batana", "btao", "kitna padega", "kitne ka",
    "kitne ki", "ka rate", "ka price", "ka daam", "kaha milega",
    "kahan milega", "near me", "mere paas", "aas paas",
    "chehre", "chehre par", "face pe", "face par", "skin pe",
    "daag", "dhabbe", "pimples", "pimple", "acne", "daane",
    "glow", "nikhar", "rangat", "blackheads", "whiteheads",
    "baal katwane", "baal trim", "baal straight", "hair fall",
    "dulhan ke liye", "party ke liye", "function ke liye",
    "sajna", "taiyar hona", "nails", "nakhun", "nakhoon",
    "parlor", "parlour", "beauty parlour", "beauty parlor",
    "facial karwana", "waxing karwana", "makeup karwana",
    "threading karwana", "haircut karwana", "spa karwana"
]

GREETINGS = [
    "hi", "hello", "hey", "namaste", "नमस्ते", "नमस्कार",
    "good morning", "good afternoon", "good evening"
]

SERVICE_TERMS = [
    "hair spa", "haircut", "hair cut", "skin care", "skincare",
    "manicure", "pedicure", "threading", "waxing", "facial",
    "makeup", "bridal", "eyebrow", "nail", "hair", "spa",
    "फेशियल", "फेसियल", "वैक्सिंग", "थ्रेडिंग", "मेकअप",
    "हेयर स्पा", "हेयरकट", "नेल", "मैनिक्योर", "पेडिक्योर",
    "facial karwana", "facial karwani", "face cleanup", "cleanup",
    "haircut karwana", "baal katwana", "hair trim", "hair spa",
    "waxing karwana", "threading karwana", "makeup karwana",
    "party makeup", "bridal makeup", "nail art", "nails",
    "skin treatment", "pimple", "pimples", "acne", "blackheads",
    "whiteheads", "skin glow", "face glow"
]

DATABASE_INTENT_TERMS = [
    "parlour", "parlor", "salon", "nearby", "near me", "available",
    "availability", "service", "services", "price", "prices", "rate",
    "rates", "cost", "kitna", "kitne", "daam", "keemat", "book",
    "booking", "appointment", "facial", "waxing", "threading",
    "haircut", "hair cut", "hair spa", "makeup", "manicure", "pedicure",
    "फेशियल", "फेसियल", "वैक्सिंग", "थ्रेडिंग", "मेकअप", "पार्लर",
    "सर्विस", "सेवा", "कीमत", "दाम", "रेट", "कितना", "कितने",
    "बुकिंग", "बुक", "अपॉइंटमेंट", "हेयरकट", "हेयर स्पा", "नेल",
    "kitna padega", "kitne ka", "kitne ki", "ka rate", "ka price",
    "ka daam", "kaha milega", "kahan milega", "mere paas",
    "aas paas", "near me", "facial karwana", "waxing karwana",
    "threading karwana", "makeup karwana", "haircut karwana",
    "baal katwana", "party makeup", "bridal makeup", "nail art",
    "cleanup", "face cleanup", "skin treatment"
]


def get_connection():
    """Connect to the GlamBook SQLite database in the project folder."""
    conn = sqlite3.connect(str(DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def is_beauty_query(message):
    """Return True for supported English, Hinglish and Hindi beauty queries."""
    if not message or not message.strip():
        return False

    text = message.lower().strip()
    if any(
        text == greeting or text.startswith(greeting + " ")
        for greeting in GREETINGS
    ):
        return True

    return any(keyword in text for keyword in BEAUTY_KEYWORDS)


def get_approved_parlours():
    conn = get_connection()
    try:
        return conn.execute("""
            SELECT id, name, address, city, phone
            FROM parlours
            WHERE is_verified = 1
              AND LOWER(COALESCE(status, '')) = 'approved'
            ORDER BY name COLLATE NOCASE
        """).fetchall()
    finally:
        conn.close()


def get_available_services(parlour_id):
    conn = get_connection()
    try:
        return conn.execute("""
            SELECT id, service_name, category, price, duration
            FROM services
            WHERE parlour_id = ?
              AND COALESCE(is_available, 0) = 1
            ORDER BY service_name COLLATE NOCASE
        """, (int(parlour_id),)).fetchall()
    finally:
        conn.close()


def get_available_slots(parlour_id, booking_date):
    """Use the same demo slot range as the existing Book Appointment page."""
    start_time = datetime.strptime("09:00", "%H:%M")
    all_times = [
        (start_time + timedelta(minutes=30 * index)).strftime("%I:%M %p")
        for index in range(19)
    ]

    conn = get_connection()
    try:
        rows = conn.execute("""
            SELECT booking_time
            FROM bookings
            WHERE parlour_id = ?
              AND booking_date = ?
              AND LOWER(status) IN ('pending', 'confirmed')
        """, (int(parlour_id), booking_date.isoformat())).fetchall()

        booked = {row["booking_time"] for row in rows}
        return [slot for slot in all_times if slot not in booked]
    finally:
        conn.close()


def create_booking(customer_id, parlour_id, service_id, booking_date, booking_time):
    """Create a pending booking after explicit customer confirmation."""
    if not customer_id:
        return False, "Please log in with your customer account before booking.", None

    try:
        customer_id = int(customer_id)
        parlour_id = int(parlour_id)
        service_id = int(service_id)
        parsed_date = date.fromisoformat(str(booking_date))
    except (TypeError, ValueError):
        return False, "Some booking details are invalid. Let's start again.", None

    if parsed_date < date.today():
        return False, "Please choose today or a future date.", None

    conn = get_connection()
    try:
        conn.execute("BEGIN IMMEDIATE")

        customer = conn.execute("""
            SELECT id, name, email, role
            FROM users
            WHERE id = ?
        """, (customer_id,)).fetchone()

        if not customer or str(customer["role"]).lower() != "customer":
            conn.rollback()
            return False, "Customer login could not be verified. Please log in again.", None

        parlour = conn.execute("""
            SELECT id, name, address, city, owner_id, phone
            FROM parlours
            WHERE id = ?
              AND is_verified = 1
              AND LOWER(COALESCE(status, '')) = 'approved'
        """, (parlour_id,)).fetchone()

        if not parlour:
            conn.rollback()
            return False, "This parlour is no longer approved or available.", None

        service = conn.execute("""
            SELECT id, service_name, price, duration
            FROM services
            WHERE id = ?
              AND parlour_id = ?
              AND COALESCE(is_available, 0) = 1
        """, (service_id, parlour_id)).fetchone()

        if not service:
            conn.rollback()
            return False, "This service is no longer available. Please choose another.", None

        start_time = datetime.strptime("09:00", "%H:%M")
        valid_slots = {
            (start_time + timedelta(minutes=30 * index)).strftime("%I:%M %p")
            for index in range(19)
        }
        if booking_time not in valid_slots:
            conn.rollback()
            return False, "That is not a valid appointment time. Please select an available slot.", None

        taken = conn.execute("""
            SELECT id
            FROM bookings
            WHERE parlour_id = ?
              AND booking_date = ?
              AND booking_time = ?
              AND LOWER(status) IN ('pending', 'confirmed')
            LIMIT 1
        """, (parlour_id, parsed_date.isoformat(), booking_time)).fetchone()

        if taken:
            conn.rollback()
            return False, "Sorry, that slot was just booked. Please choose another available time.", None

        cursor = conn.execute("""
            INSERT INTO bookings (
                customer_id, parlour_id, service_id,
                booking_date, booking_time, status
            )
            VALUES (?, ?, ?, ?, ?, 'pending')
        """, (
            customer_id, parlour_id, service_id,
            parsed_date.isoformat(), booking_time
        ))
        booking_id = cursor.lastrowid

        owner = conn.execute("""
            SELECT name, email
            FROM users
            WHERE id = ?
        """, (parlour["owner_id"],)).fetchone()

        conn.commit()

        details = {
            "booking_id": booking_id,
            "customer_id": customer_id,
            "customer_name": customer["name"],
            "customer_email": customer["email"],
            "parlour_id": parlour["id"],
            "parlour": parlour["name"],
            "address": parlour["address"],
            "city": parlour["city"],
            "service_id": service["id"],
            "service": service["service_name"],
            "date": parsed_date.isoformat(),
            "time": booking_time,
            "price": service["price"],
            "duration": service["duration"],
            "owner_name": owner["name"] if owner else "",
            "owner_email": owner["email"] if owner else None,
            "owner_phone": parlour["phone"]
        }
        return True, "Your booking request has been submitted.", details

    except sqlite3.IntegrityError:
        conn.rollback()
        return False, "This time slot is already booked. Please choose another.", None
    except sqlite3.Error as error:
        conn.rollback()
        return False, f"I couldn't save the booking because of a database error: {error}", None
    finally:
        conn.close()


def get_database_information(message):
    conn = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT DISTINCT city
            FROM parlours
            WHERE is_verified = 1
              AND LOWER(COALESCE(status, '')) = 'approved'
              AND city IS NOT NULL
              AND TRIM(city) != ''
        """)

        city = None
        message_lower = message.lower()
        for row in cursor.fetchall():
            candidate = str(row["city"]).strip()
            if candidate and re.search(
                rf"(?<![a-z0-9]){re.escape(candidate.lower())}(?![a-z0-9])",
                message_lower
            ):
                city = candidate
                break

        service = next(
            (term for term in sorted(SERVICE_TERMS, key=len, reverse=True)
             if term in message_lower),
            None
        )

        query = """
            SELECT p.name AS parlour_name, p.address, p.city,
                   s.service_name, s.category, s.price, s.duration
            FROM parlours p
            INNER JOIN services s ON s.parlour_id = p.id
            WHERE p.is_verified = 1
              AND LOWER(COALESCE(p.status, '')) = 'approved'
              AND COALESCE(s.is_available, 0) = 1
        """
        params = []

        if city:
            query += " AND LOWER(p.city) = LOWER(?)"
            params.append(city)

        if service:
            query += """
                AND (
                    LOWER(s.service_name) LIKE ?
                    OR LOWER(COALESCE(s.category, '')) LIKE ?
                    OR LOWER(COALESCE(s.description, '')) LIKE ?
                )
            """
            term = f"%{service.lower()}%"
            params.extend([term, term, term])

        query += " ORDER BY p.name, s.service_name LIMIT 30"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        if not rows:
            return "No matching approved parlour/service records were found in the current database."

        lines = ["Verified GlamBook parlours and available services:"]
        for row in rows:
            lines.append(
                f"- Parlour: {row['parlour_name']}; City: {row['city']}; "
                f"Address: {row['address']}; Service: {row['service_name']}; "
                f"Category: {row['category'] or 'Not specified'}; "
                f"Price: Rs. {row['price']}; Duration: {row['duration']} minutes."
            )
        return "\n".join(lines)

    except sqlite3.Error as error:
        return f"I couldn't read the GlamBook database. Database detail: {error}"
    finally:
        if conn is not None:
            conn.close()


def _needs_database_lookup(message):
    text = message.lower()
    return any(term in text for term in DATABASE_INTENT_TERMS)


@lru_cache(maxsize=1)
def _get_chatbot_llm():
    """Reuse the Ollama client rather than constructing it on every message."""
    return ChatOllama(
        model=MODEL_NAME,
        temperature=0.2,
        num_predict=256,
        keep_alive="10m",
    )


def stream_chatbot_response(message):
    """Stream the answer in chunks for progressive display in Streamlit."""
    if not message or not message.strip():
        yield "Please type a question about GlamBook or beauty services."
        return

    if not is_beauty_query(message):
        yield (
            "I'm GlamBook Beauty Assistant. I can help with parlour services, "
            "beauty care, salon information, and appointment booking. "
            "Please ask me something related to these topics."
        )
        return

    text = message.lower().strip()
    if any(
        text == greeting or text.startswith(greeting + " ")
        for greeting in GREETINGS
    ):
        yield (
            "Hello! Welcome to GlamBook. I can help you find registered "
            "parlours, check services and prices, or guide you through booking. "
            "If you'd like, say 'help me book an appointment'."
        )
        return

    database_information = ""
    if _needs_database_lookup(message):
        database_information = get_database_information(message)

    if database_information:
        human_message = (
            f"Customer question:\n{message}\n\n"
            f"Verified database information:\n{database_information}\n\n"
            "Use only this information for actual parlour names, "
            "services, prices, and durations. Do not invent slots."
        )
    else:
        human_message = (
            f"Customer question:\n{message}\n\n"
            "No live database results were supplied. Do not invent "
            "GlamBook records, prices, parlours, slots, or booking status."
        )

    try:
        for chunk in _get_chatbot_llm().stream([
            ("system", SYSTEM_PROMPT),
            ("human", human_message),
        ]):
            piece = getattr(chunk, "content", "")

            if isinstance(piece, str) and piece:
                yield piece
            elif isinstance(piece, list):
                for block in piece:
                    if isinstance(block, dict) and block.get("type") == "text":
                        text_piece = block.get("text", "")
                        if text_piece:
                            yield text_piece

    except Exception as error:
        print(f"GlamBook Ollama error: {error}")
        if database_information:
            yield database_information
        else:
            yield (
                "Sorry, I couldn't connect to the AI service. Please check "
                "that Ollama is running and that the llama3.1 model is installed."
            )


def get_chatbot_response(message):
    """Backward-compatible response function for any older project modules."""
    return "".join(stream_chatbot_response(message))