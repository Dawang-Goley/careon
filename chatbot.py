from flask import Blueprint, request, jsonify, session
import urllib.request, urllib.error, json
import os
from database import get_db

# ─── Clinic email config ────────────────────────────────────────────────────────
import smtplib
from email.message import EmailMessage

EMAIL_ADDRESS      = "careon434@gmail.com"
EMAIL_PASSWORD     = "tytxwaipkzcevuct"
CLINIC_EMAIL       = "kristuclinic@gmail.com"
ADMIN_NOTIFY_EMAIL = os.environ.get("ADMIN_NOTIFY_EMAIL", "kristuclinic@gmail.com")

def _send_email(to, subject, body):
    """Best-effort email — never raises."""
    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg["Subject"] = subject
        msg["From"]    = EMAIL_ADDRESS
        msg["To"]      = to
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            s.send_message(msg)
    except Exception as e:
        print(f"Email error: {e}")

chatbot_bp = Blueprint('chatbot', __name__)

# ✅ Groq API credentials
GROQ_API_KEY = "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"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "llama-3.3-70b-versatile"

# ─── Emergency symptom keywords ─────────────────────────────────────────────────
EMERGENCY_KEYWORDS = [
    "chest pain", "heart attack", "can't breathe", "cannot breathe",
    "difficulty breathing", "stroke", "unconscious", "unresponsive",
    "severe bleeding", "heavy bleeding", "not breathing", "seizure",
    "fits", "collapsed", "paralysis", "sudden numbness", "anaphylaxis",
    "allergic reaction", "choking", "poisoning", "overdose",
    "severe burn", "head injury", "brain injury", "cardiac arrest",
    "critical", "emergency", "urgent help", "dying", "life threatening"
]

BASE_SYSTEM_PROMPT = """You are a helpful hospital assistant for Careon.
You assist patients, doctors, and admins clearly and concisely.

Hospital Info:
- General Timings: 9 AM to 8 PM (Mon-Sat)
- Emergency: Available 24x7
- Phone: 7029790774
- Email: kristuclinic@gmail.com
- Address: K.Narayana Pura, Kothnur, Bengaluru - 560077

{doctor_schedule_block}

You can help with:
- Booking appointments: guide to /patient/book
- Finding doctors by speciality
- Telling patients which days and hours a doctor is available
- Explaining HMS features (login, dashboard, history)
- General health FAQs
- Emergency guidance (direct to Emergency button or call hospital immediately)

Rules:
- Never diagnose or prescribe medication
- Always recommend consulting a real doctor for medical issues
- Be warm, short, and to the point (2-4 sentences unless more detail is needed)
- If unsure, say so honestly and suggest contacting the hospital directly
- For ANY life-threatening symptoms (chest pain, trouble breathing, stroke etc.) immediately tell the user to press the EMERGENCY button or call the hospital
"""


def build_doctor_schedule_block():
    """Fetch all doctors from DB and return a formatted schedule string."""
    try:
        db   = get_db()
        rows = db.execute(
            "SELECT name, speciality, available, time_start, time_end FROM doctors ORDER BY speciality"
        ).fetchall()
        db.close()

        if not rows:
            return "Doctor Schedule: Please contact the hospital for doctor availability."

        lines = ["Doctor Schedule (available days and hours):"]
        for r in rows:
            ts = r["time_start"] or "09:00"
            te = r["time_end"]   or "17:00"
            lines.append(
                "  - {} ({}) -- {}, {}--{}".format(r["name"], r["speciality"], r["available"], ts, te)
            )
        return "\n".join(lines)
    except Exception:
        return "Doctor Schedule: Please contact the hospital for doctor availability."


def is_emergency_message(text):
    lower = text.lower()
    return any(kw in lower for kw in EMERGENCY_KEYWORDS)


def call_groq(messages):
    payload = json.dumps({
        "model": GROQ_MODEL, "max_tokens": 500,
        "temperature": 0.7, "messages": messages
    }).encode("utf-8")

    req = urllib.request.Request(
        GROQ_API_URL, data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer {}".format(GROQ_API_KEY),
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Accept": "application/json",
        }, method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        result = json.loads(resp.read().decode())
        return result["choices"][0]["message"]["content"]


# ─── Main Chat Endpoint ──────────────────────────────────────────────────────────
@chatbot_bp.route("/chatbot/send", methods=["POST"])
def chatbot_send():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    user_message = data.get("message", "").strip()
    history      = data.get("history", [])
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Emergency detection
    if is_emergency_message(user_message):
        reply = (
            "EMERGENCY_DETECTED::"
            "This sounds like a critical medical situation. "
            "Please click the EMERGENCY button below to alert our team immediately, "
            "or call us at 7029790774. "
            "If life-threatening, call 108 (Ambulance) without delay. "
            "Our staff will prioritise you above all other cases."
        )
        return jsonify({"reply": reply, "is_emergency": True})

    # Build dynamic system prompt with live doctor schedules
    doctor_block  = build_doctor_schedule_block()
    system_prompt = BASE_SYSTEM_PROMPT.format(doctor_schedule_block=doctor_block)

    messages = [{"role": "system", "content": system_prompt}]
    messages += history[-10:]
    messages.append({"role": "user", "content": user_message})

    try:
        reply = call_groq(messages)
        return jsonify({"reply": reply, "is_emergency": False})
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:    msg = json.loads(body).get("error", {}).get("message", body)
        except: msg = body
        if e.code == 401: return jsonify({"reply": "Invalid API key. Check chatbot.py."}), 200
        if e.code == 429: return jsonify({"reply": "Rate limit hit. Please wait a moment."}), 200
        if e.code == 403: return jsonify({"reply": "Access blocked. Try switching to mobile hotspot."}), 200
        return jsonify({"reply": "API error ({}): {}".format(e.code, msg)}), 200
    except Exception as e:
        return jsonify({"reply": "Error: {}. Please try again.".format(str(e))}), 200


# ─── Emergency Case Submission ───────────────────────────────────────────────────
@chatbot_bp.route("/chatbot/emergency", methods=["POST"])
def chatbot_emergency():
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    patient_name    = data.get("patient_name", "Unknown").strip()
    patient_age     = data.get("patient_age", "").strip()
    patient_gender  = data.get("patient_gender", "").strip()
    patient_phone   = data.get("patient_phone", "").strip()
    patient_address = data.get("patient_address", "").strip()
    symptoms        = data.get("symptoms", "Not specified").strip()
    severity        = data.get("severity", "Critical").strip()

    try:
        db = get_db()
        doctor = db.execute(
            "SELECT id, name, email FROM doctors WHERE speciality='General Physician' LIMIT 1"
        ).fetchone()
        doctor_id    = doctor["id"]    if doctor else None
        doctor_name  = doctor["name"]  if doctor else "Unassigned"
        doctor_email = doctor["email"] if doctor else None

        db.execute("""
            INSERT INTO emergency_cases
                (patient_name, patient_phone, patient_address, patient_age, patient_gender, symptoms, severity, assigned_doctor_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (patient_name, patient_phone, patient_address, patient_age, patient_gender, symptoms, severity, doctor_id))
        db.commit()
        db.close()

        # ── Email to clinic ─────────────────────────────────────────────────────
        clinic_body = (
            "🚨 EMERGENCY ALERT — Careon HMS\n"
            "--------------------------------------------------\n\n"
            f"A critical case has been submitted via the chatbot.\n\n"
            f"  Patient Name    : {patient_name}\n"
            f"  Age             : {patient_age or 'Not provided'}\n"
            f"  Gender          : {patient_gender or 'Not provided'}\n"
            f"  Phone           : {patient_phone or 'Not provided'}\n"
            f"  Address         : {patient_address or 'Not provided'}\n"
            f"  Severity        : {severity}\n"
            f"  Symptoms        : {symptoms}\n\n"
            f"  Auto-assigned to: {doctor_name}\n\n"
            "Please log in to the Admin Emergency Panel immediately:\n"
            "  http://localhost:5000/admin/emergency\n\n"
            "Call the patient if a phone number is provided above.\n"
            "For ambulance dispatch: 108\n"
        )
        _send_email(CLINIC_EMAIL, f"🚨 EMERGENCY: {severity} case — {patient_name}", clinic_body)
        if ADMIN_NOTIFY_EMAIL and ADMIN_NOTIFY_EMAIL != CLINIC_EMAIL:
            _send_email(ADMIN_NOTIFY_EMAIL, f"🚨 EMERGENCY: {severity} case — {patient_name}", clinic_body)

        # ── Email to assigned doctor ─────────────────────────────────────────────
        if doctor_email:
            doc_body = (
                f"Dear {doctor_name},\n\n"
                "You have been assigned an EMERGENCY CASE via Careon HMS.\n"
                "Please attend to this patient IMMEDIATELY — they take priority over all scheduled appointments.\n\n"
                f"  Patient Name : {patient_name}\n"
                f"  Age          : {patient_age or 'Not provided'}\n"
                f"  Gender       : {patient_gender or 'Not provided'}\n"
                f"  Phone        : {patient_phone or 'Not provided'}\n"
                f"  Address      : {patient_address or 'Not provided'}\n"
                f"  Severity     : {severity}\n"
                f"  Symptoms     : {symptoms}\n\n"
                "Log in to your Emergency Queue:\n"
                "  http://localhost:5000/doctor/emergency\n\n"
                "Careon — Emergency Response System"
            )
            _send_email(doctor_email, f"🚨 Emergency Assigned to You — {patient_name}", doc_body)

        return jsonify({
            "success": True,
            "message": "Emergency alert sent! Our team has been notified and will attend to you immediately."
        })
    except Exception as ex:
        return jsonify({"success": False, "message": "Error: {}".format(str(ex))}), 500


# ─── Doctor Schedule API ─────────────────────────────────────────────────────────
@chatbot_bp.route("/chatbot/doctors", methods=["GET"])
def chatbot_doctors():
    try:
        db   = get_db()
        rows = db.execute(
            "SELECT name, speciality, available, time_start, time_end, phone FROM doctors ORDER BY speciality"
        ).fetchall()
        db.close()
        return jsonify({"doctors": [dict(r) for r in rows]})
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500
