# Load environment variables FIRST — before any other imports read os.environ
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, rely on system environment variables

from flask import Flask, render_template, request, redirect, session, url_for, flash
import sqlite3, uuid, os
from database import init_db, get_db
from werkzeug.security import generate_password_hash, check_password_hash
from chatbot import chatbot_bp
from symptom_checker import symptom_bp

app = Flask(__name__)
app.secret_key = "hms_secret_2024"

# Jinja filter — always show exactly one "Dr." prefix
@app.template_filter("dr")
def dr_filter(name):
    name = (name or "").strip()
    # Strip any existing Dr./dr./DR. prefix
    import re
    name = re.sub(r"^[Dd][Rr]\.?\s*", "", name).strip()
    return "Dr. " + name
app.register_blueprint(chatbot_bp)
app.register_blueprint(symptom_bp)
init_db()

# ─── EMAIL CONFIG ──────────────────────────────────────────────────────────────
import smtplib, random
from email.message import EmailMessage

EMAIL_ADDRESS  = "careon434@gmail.com"
EMAIL_PASSWORD = "tytxwaipkzcevuct"

def send_email(to, subject, body, html_body=None):
    try:
        msg = EmailMessage()
        msg.set_content(body)
        if html_body:
            msg.add_alternative(html_body, subtype="html")
        msg["Subject"] = subject
        msg["From"]    = f"Careon HMS <{EMAIL_ADDRESS}>"
        msg["To"]      = to
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
            s.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            s.send_message(msg)
    except Exception as e:
        print(f"Email error: {e}")

def send_prescription_email(patient_email, patient_name, doctor_name, speciality,
                             visit_date, diagnosis, prescription, notes, record_id):
    plain = (
        f"Dear {patient_name},\n\n"
        f"Your prescription from your visit on {visit_date} is ready.\n\n"
        f"Doctor  : Dr. {doctor_name}\n"
        f"Speciality: {speciality}\n"
        f"Date    : {visit_date}\n\n"
        f"DIAGNOSIS:\n{diagnosis}\n\n"
        f"PRESCRIPTION:\n{prescription or 'N/A'}\n\n"
        f"NOTES:\n{notes or 'N/A'}\n\n"
        f"You can log in to Careon HMS to view and print the full prescription.\n\n"
        f"Regards,\nCareon Hospital Management System"
    )

    rx_rows = ""
    if prescription:
        for line in prescription.strip().split("\n"):
            line = line.strip()
            if line:
                rx_rows += f"""
                <tr>
                  <td style="padding:10px 14px;border-bottom:1px solid #f1f5f9;font-size:14px;color:#1e293b;">
                    <i>💊</i> &nbsp;{line}
                  </td>
                </tr>"""
    else:
        rx_rows = '<tr><td style="padding:10px 14px;color:#64748b;font-size:13px;">No prescription medicines listed.</td></tr>'

    notes_block = ""
    if notes:
        notes_block = f"""
        <div style="background:#fefce8;border-left:4px solid #f59e0b;border-radius:0 10px 10px 0;padding:14px 18px;margin-top:18px;">
          <p style="margin:0 0 4px;font-size:12px;font-weight:700;color:#92400e;text-transform:uppercase;letter-spacing:1px;">Doctor's Notes</p>
          <p style="margin:0;font-size:14px;color:#1e293b;">{notes}</p>
        </div>"""

    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"></head>
<body style="margin:0;padding:0;background:#f1f5f9;font-family:'Segoe UI',Arial,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9;padding:32px 0;">
  <tr><td align="center">
    <table width="600" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:20px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">

      <!-- Header -->
      <tr>
        <td style="background:linear-gradient(135deg,#0f2856,#1a4fa3,#0ea5e9);padding:32px 36px;">
          <p style="margin:0 0 4px;font-size:22px;font-weight:800;color:#fff;">🏥 Careon HMS</p>
          <p style="margin:0;font-size:13px;color:rgba(255,255,255,0.75);">Hospital Management System — Official Prescription</p>
        </td>
      </tr>

      <!-- Greeting -->
      <tr>
        <td style="padding:28px 36px 0;">
          <p style="margin:0 0 6px;font-size:18px;font-weight:700;color:#0f172a;">Dear {patient_name},</p>
          <p style="margin:0;font-size:14px;color:#475569;">Your prescription from your recent visit is ready. Please find the details below.</p>
        </td>
      </tr>

      <!-- Visit Info -->
      <tr>
        <td style="padding:20px 36px 0;">
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc;border-radius:12px;overflow:hidden;border:1px solid #e2e8f0;">
            <tr>
              <td style="padding:14px 18px;border-bottom:1px solid #e2e8f0;">
                <span style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:1px;">Doctor</span><br>
                <span style="font-size:15px;font-weight:700;color:#0f172a;">Dr. {doctor_name}</span>
                <span style="font-size:13px;color:#64748b;"> — {speciality}</span>
              </td>
            </tr>
            <tr>
              <td style="padding:14px 18px;border-bottom:1px solid #e2e8f0;">
                <span style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:1px;">Visit Date</span><br>
                <span style="font-size:14px;color:#1e293b;font-weight:600;">📅 {visit_date}</span>
              </td>
            </tr>
            <tr>
              <td style="padding:14px 18px;">
                <span style="font-size:11px;font-weight:700;color:#94a3b8;text-transform:uppercase;letter-spacing:1px;">Diagnosis</span><br>
                <span style="font-size:14px;color:#1e293b;font-weight:600;">🩺 {diagnosis}</span>
              </td>
            </tr>
          </table>
        </td>
      </tr>

      <!-- Prescription -->
      <tr>
        <td style="padding:20px 36px 0;">
          <p style="margin:0 0 10px;font-size:13px;font-weight:700;color:#1e40af;text-transform:uppercase;letter-spacing:1px;">💊 Prescribed Medicines</p>
          <table width="100%" cellpadding="0" cellspacing="0" style="background:#f0f9ff;border-radius:12px;overflow:hidden;border:1px solid #bfdbfe;">
            {rx_rows}
          </table>
          {notes_block}
        </td>
      </tr>

      <!-- CTA Button -->
      <tr>
        <td style="padding:28px 36px 0;text-align:center;">
          <a href="https://your-careon-domain.com/print/prescription/{record_id}"
             style="display:inline-block;background:linear-gradient(135deg,#0f2856,#1e40af);color:#fff;text-decoration:none;
                    border-radius:10px;padding:13px 32px;font-size:14px;font-weight:700;
                    box-shadow:0 4px 16px rgba(30,64,175,0.30);">
            🖨️ View &amp; Print Full Prescription
          </a>
          <p style="margin:10px 0 0;font-size:12px;color:#94a3b8;">Or log in to Careon HMS → Medical Records</p>
        </td>
      </tr>

      <!-- Footer -->
      <tr>
        <td style="padding:28px 36px 32px;">
          <hr style="border:none;border-top:1px solid #f1f5f9;margin:0 0 20px;">
          <p style="margin:0;font-size:12px;color:#94a3b8;text-align:center;">
            This is an automated email from <strong>Careon Hospital Management System</strong>.<br>
            Please do not reply to this email. For queries, contact your hospital directly.
          </p>
        </td>
      </tr>

    </table>
  </td></tr>
</table>
</body>
</html>"""

    send_email(
        patient_email,
        f"Your Prescription is Ready — Careon HMS ({visit_date})",
        plain,
        html_body=html
    )

def generate_otp():
    return str(random.randint(100000, 999999))

# ─── HOME ──────────────────────────────────────────────────────────────────────
@app.route("/")
def home():
    db = get_db()
    doctors = db.execute("SELECT id, name, speciality, available, time_start, time_end, photo FROM doctors ORDER BY speciality, name").fetchall()
    specialities = sorted(set(d["speciality"] for d in doctors))
    db.close()
    return render_template("home.html", doctors=doctors, specialities=specialities)

# ══════════════════════════════════════════════════════════════
#  PATIENT ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/patient/signup", methods=["GET","POST"])
def patient_signup():
    if request.method == "POST":
        email = request.form["email"].strip()
        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if existing:
            db.close()
            return render_template("patient_signup.html", error="Email already registered. Please login.")
        otp = generate_otp()
        db.execute("DELETE FROM otp_verifications WHERE email=?", (email,))
        db.execute("INSERT INTO otp_verifications (email, otp) VALUES (?,?)", (email, otp))
        db.commit(); db.close()
        send_email(email, "Your Careon Verification OTP",
            f"Welcome to Careon!\n\nYour OTP for email verification is: {otp}\n\nThis OTP is valid for 5 minutes.\n\nIgnore if not you.")
        return render_template("verify_otp.html", email=email)
    return render_template("patient_signup.html")

@app.route("/verify-otp", methods=["POST"])
def verify_otp():
    import datetime
    email = request.form["email"].strip()
    otp   = request.form["otp"].strip()
    db    = get_db()
    rec   = db.execute(
        "SELECT * FROM otp_verifications WHERE email=? AND otp=? AND is_used=0", (email, otp)
    ).fetchone()
    if not rec:
        db.close()
        return render_template("verify_otp.html", email=email, error="Invalid OTP. Please try again.")
    created = datetime.datetime.strptime(rec["created_at"], "%Y-%m-%d %H:%M:%S")
    if (datetime.datetime.utcnow() - created).total_seconds() > 300:
        db.close()
        return render_template("verify_otp.html", email=email, error="OTP expired. Please signup again.")
    db.execute("UPDATE otp_verifications SET is_used=1 WHERE email=?", (email,))
    db.commit(); db.close()
    return redirect(url_for("create_password", email=email))

@app.route("/resend-otp", methods=["POST"])
def resend_otp():
    email = request.form["email"].strip()
    db    = get_db()
    existing = db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
    if existing:
        db.close()
        return render_template("patient_signup.html", error="Email already registered. Please login.")
    otp = generate_otp()
    db.execute("DELETE FROM otp_verifications WHERE email=?", (email,))
    db.execute("INSERT INTO otp_verifications (email, otp) VALUES (?,?)", (email, otp))
    db.commit(); db.close()
    send_email(email, "Your Careon Verification OTP",
        f"Your new OTP is: {otp}\n\nThis OTP is valid for 5 minutes.")
    return render_template("verify_otp.html", email=email, success="New OTP sent! Check your email.")

@app.route("/create-password", methods=["GET","POST"])
def create_password():
    email = request.args.get("email") or request.form.get("email")
    if request.method == "POST":
        name     = request.form["name"].strip()
        password = request.form["password"]
        phone    = request.form.get("phone","").strip()
        age      = request.form.get("age","").strip()
        gender   = request.form.get("gender","").strip()
        db = get_db()
        if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
            db.close()
            return redirect(url_for("patient_login"))
        db.execute(
            "INSERT INTO users (name, email, password, phone, age, gender, role) VALUES (?,?,?,?,?,?,?)",
            (name, email, generate_password_hash(password), phone, age, gender, "patient")
        )
        db.commit(); db.close()
        return redirect(url_for("patient_login"))
    return render_template("create_password.html", email=email)

@app.route("/patient/login", methods=["GET","POST"])
def patient_login():
    if request.method == "POST":
        email    = request.form["email"].strip()
        password = request.form["password"]
        db = get_db()
        p = db.execute("SELECT * FROM users WHERE email=? AND role='patient'", (email,)).fetchone()
        db.close()
        if p and check_password_hash(p["password"], password):
            session["user_id"] = p["id"]
            session["role"]    = "patient"
            session["name"]    = p["name"]
            session["photo"]   = p["photo"] if p["photo"] else ""
            return redirect(url_for("patient_dashboard"))
        return render_template("patient_login.html", error="Invalid email or password.")
    return render_template("patient_login.html")

@app.route("/patient/dashboard")
def patient_dashboard():
    if session.get("role") != "patient":
        return redirect(url_for("patient_login"))
    db = get_db()
    uid = session["user_id"]
    upcoming = db.execute("""
        SELECT a.id, a.date, a.time_slot, a.status, a.reason, d.name as dname, d.speciality
        FROM appointments a JOIN doctors d ON a.doctor_id=d.id
        WHERE a.patient_id=? AND a.date >= date('now')
        ORDER BY a.date ASC LIMIT 3
    """, (uid,)).fetchall()
    total_appts = db.execute("SELECT COUNT(*) as c FROM appointments WHERE patient_id=?", (uid,)).fetchone()["c"]
    total_records = db.execute("SELECT COUNT(*) as c FROM medical_records WHERE patient_id=?", (uid,)).fetchone()["c"]
    profile = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    db.close()
    return render_template("patient_dashboard.html",
        upcoming=upcoming, total_appts=total_appts,
        total_records=total_records, profile=profile)

@app.route("/patient/book", methods=["GET","POST"])
def patient_book():
    if session.get("role") != "patient":
        return redirect(url_for("patient_login"))
    db = get_db()
    if request.method == "POST":
        doctor_id = request.form["doctor_id"]
        date      = request.form["date"]
        time_slot = request.form["time_slot"]
        reason    = request.form.get("reason","").strip()
        # Check for double booking
        clash = db.execute("""
            SELECT id FROM appointments
            WHERE doctor_id=? AND date=? AND time_slot=? AND status != 'Cancelled'
        """, (doctor_id, date, time_slot)).fetchone()
        if clash:
            doctors = db.execute("SELECT * FROM doctors ORDER BY name").fetchall()
            db.close()
            return render_template("patient_book.html", doctors=doctors,
                error="That time slot is already booked. Please choose another.")
        db.execute("""
            INSERT INTO appointments (patient_id, doctor_id, date, time_slot, reason, status)
            VALUES (?,?,?,?,?,'Pending')
        """, (session["user_id"], doctor_id, date, time_slot, reason))
        db.commit()
        # Notify patient
        p = db.execute("SELECT email, name FROM users WHERE id=?", (session["user_id"],)).fetchone()
        d = db.execute("SELECT name, email FROM doctors WHERE id=?", (doctor_id,)).fetchone()
        send_email(p["email"], "Appointment Confirmed - HMS",
            f"Hi {p['name']},\n\nYour appointment with Dr. {d['name'].lstrip("Dr. ").lstrip("Dr.").strip()} is confirmed.\nDate: {date} | Time: {time_slot}\n\nCareon")
        # Notify doctor
        send_email(d["email"], "New Appointment Scheduled - HMS",
            f"Hi Dr. {d['name'].lstrip("Dr. ").lstrip("Dr.").strip()},\n\nA new appointment has been booked with you.\nPatient: {p['name']}\nDate: {date} | Time: {time_slot}\nReason: {reason or 'Not specified'}\n\nCareon")
        db.close()
        return redirect(url_for("patient_appointments"))
    doctors = db.execute("SELECT * FROM doctors ORDER BY speciality, name").fetchall()
    db.close()
    return render_template("patient_book.html", doctors=doctors)

@app.route("/patient/appointments")
def patient_appointments():
    if session.get("role") != "patient":
        return redirect(url_for("patient_login"))
    db = get_db()
    appointments = db.execute("""
        SELECT a.*, d.name as dname, d.speciality,
               mr.id as record_id, mr.diagnosis, mr.prescription
        FROM appointments a
        JOIN doctors d ON a.doctor_id=d.id
        LEFT JOIN medical_records mr
          ON mr.patient_id = a.patient_id AND mr.doctor_id = a.doctor_id
          AND mr.visit_date = a.date
        WHERE a.patient_id=? ORDER BY a.date DESC
    """, (session["user_id"],)).fetchall()
    db.close()
    return render_template("patient_appointments.html", appointments=appointments)

@app.route("/patient/cancel/<int:appt_id>")
def patient_cancel(appt_id):
    if session.get("role") != "patient":
        return redirect(url_for("patient_login"))
    db = get_db()
    db.execute("UPDATE appointments SET status='Cancelled' WHERE id=? AND patient_id=?",
               (appt_id, session["user_id"]))
    db.commit(); db.close()
    return redirect(url_for("patient_appointments"))

@app.route("/patient/medical")
def patient_medical():
    if session.get("role") != "patient":
        return redirect(url_for("patient_login"))
    db = get_db()
    records = db.execute("""
        SELECT mr.*, d.name as dname, d.speciality
        FROM medical_records mr JOIN doctors d ON mr.doctor_id=d.id
        WHERE mr.patient_id=? ORDER BY mr.visit_date DESC
    """, (session["user_id"],)).fetchall()
    db.close()
    return render_template("patient_medical.html", records=records)

@app.route("/patient/profile", methods=["GET","POST"])
def patient_profile():
    if session.get("role") != "patient":
        return redirect(url_for("patient_login"))
    db = get_db()
    if request.method == "POST":
        name    = request.form["name"].strip()
        phone   = request.form.get("phone","").strip()
        dob     = request.form.get("dob","")
        gender  = request.form.get("gender","")
        age     = request.form.get("age","").strip()
        address = request.form.get("address","").strip()

        # Handle profile photo upload
        photo_filename = None
        photo_file = request.files.get("photo")
        if photo_file and photo_file.filename:
            ext = os.path.splitext(photo_file.filename)[1].lower()
            if ext in [".jpg", ".jpeg", ".png", ".webp"]:
                photo_filename = "patient_" + uuid.uuid4().hex + ext
                upload_dir = os.path.join(os.path.dirname(__file__), "static", "images", "patients")
                os.makedirs(upload_dir, exist_ok=True)
                photo_file.save(os.path.join(upload_dir, photo_filename))

        if photo_filename:
            db.execute("""
                UPDATE users SET name=?, phone=?, dob=?, gender=?, age=?, address=?, photo=? WHERE id=?
            """, (name, phone, dob, gender, age, address, photo_filename, session["user_id"]))
        else:
            db.execute("""
                UPDATE users SET name=?, phone=?, dob=?, gender=?, age=?, address=? WHERE id=?
            """, (name, phone, dob, gender, age, address, session["user_id"]))
        db.commit()
        session["name"] = name
        if photo_filename:
            session["photo"] = photo_filename
        profile = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
        db.close()
        return render_template("patient_profile.html", profile=profile, success="Profile updated!")
    profile = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
    db.close()
    return render_template("patient_profile.html", profile=profile)

# ══════════════════════════════════════════════════════════════
#  DOCTOR ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/doctor/login", methods=["GET","POST"])
def doctor_login():
    if request.method == "POST":
        email    = request.form["email"].strip()
        password = request.form["password"]
        db = get_db()
        d = db.execute("SELECT * FROM doctors WHERE email=?", (email,)).fetchone()
        db.close()
        if d and check_password_hash(d["password"], password):
            session["doctor_id"] = d["id"]
            session["role"]      = "doctor"
            session["name"]      = d["name"]
            session["photo"]     = d["photo"] if d["photo"] else ""
            return redirect(url_for("doctor_dashboard"))
        return render_template("doctor_login.html", error="Invalid credentials.")
    return render_template("doctor_login.html")

@app.route("/doctor/profile", methods=["GET","POST"])
def doctor_profile():
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    db = get_db()
    if request.method == "POST":
        name       = request.form.get("name","").strip()
        phone      = request.form.get("phone","").strip()
        available  = request.form.get("available","Mon-Sat").strip()
        time_start = request.form.get("time_start","09:00").strip()
        time_end   = request.form.get("time_end","17:00").strip()
        photo_filename = None
        photo_file = request.files.get("photo")
        if photo_file and photo_file.filename:
            ext = os.path.splitext(photo_file.filename)[1].lower()
            if ext in [".jpg", ".jpeg", ".png", ".webp"]:
                photo_filename = "doc_" + uuid.uuid4().hex + ext
                upload_dir = os.path.join(os.path.dirname(__file__), "static", "images", "doctors")
                os.makedirs(upload_dir, exist_ok=True)
                photo_file.save(os.path.join(upload_dir, photo_filename))
        if photo_filename:
            db.execute("UPDATE doctors SET name=?,phone=?,available=?,time_start=?,time_end=?,photo=? WHERE id=?",
                       (name, phone, available, time_start, time_end, photo_filename, session["doctor_id"]))
        else:
            db.execute("UPDATE doctors SET name=?,phone=?,available=?,time_start=?,time_end=? WHERE id=?",
                       (name, phone, available, time_start, time_end, session["doctor_id"]))
        db.commit()
        session["name"] = name
        doc = db.execute("SELECT * FROM doctors WHERE id=?", (session["doctor_id"],)).fetchone()
        db.close()
        return render_template("doctor_profile.html", doc=doc, success="Profile updated successfully!")
    doc = db.execute("SELECT * FROM doctors WHERE id=?", (session["doctor_id"],)).fetchone()
    db.close()
    return render_template("doctor_profile.html", doc=doc)

@app.route("/doctor/remove-photo", methods=["POST"])
def doctor_remove_photo():
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    db = get_db()
    doc = db.execute("SELECT photo FROM doctors WHERE id=?", (session["doctor_id"],)).fetchone()
    if doc and doc["photo"]:
        old_path = os.path.join(os.path.dirname(__file__), "static", "images", "doctors", doc["photo"])
        if os.path.exists(old_path):
            os.remove(old_path)
        db.execute("UPDATE doctors SET photo='' WHERE id=?", (session["doctor_id"],))
        db.commit()
        session["photo"] = ""
    db.close()
    return redirect(url_for("doctor_profile"))

@app.route("/patient/remove-photo", methods=["POST"])
def patient_remove_photo():
    if session.get("role") != "patient":
        return redirect(url_for("patient_login"))
    db = get_db()
    user = db.execute("SELECT photo FROM users WHERE id=?", (session["user_id"],)).fetchone()
    if user and user["photo"]:
        old_path = os.path.join(os.path.dirname(__file__), "static", "images", "patients", user["photo"])
        if os.path.exists(old_path):
            os.remove(old_path)
        db.execute("UPDATE users SET photo='' WHERE id=?", (session["user_id"],))
        db.commit()
        session["photo"] = ""
    db.close()
    return redirect(url_for("patient_profile"))

@app.route("/doctor/dashboard")
def doctor_dashboard():
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    db = get_db()
    did = session["doctor_id"]
    today_appts = db.execute("""
        SELECT a.*, u.name as pname, u.email as pemail, u.phone as pphone
        FROM appointments a JOIN users u ON a.patient_id=u.id
        WHERE a.doctor_id=? AND a.date=date('now') AND a.status='Pending'
        ORDER BY a.time_slot
    """, (did,)).fetchall()
    upcoming = db.execute("""
        SELECT a.*, u.name as pname
        FROM appointments a JOIN users u ON a.patient_id=u.id
        WHERE a.doctor_id=? AND a.date > date('now') AND a.status='Pending'
        ORDER BY a.date, a.time_slot LIMIT 5
    """, (did,)).fetchall()
    total = db.execute("SELECT COUNT(*) as c FROM appointments WHERE doctor_id=?", (did,)).fetchone()["c"]
    total_patients = db.execute("""
        SELECT COUNT(DISTINCT patient_id) as c FROM appointments WHERE doctor_id=?
    """, (did,)).fetchone()["c"]
    # All active emergencies — show on dashboard so doctor is always aware
    my_emergencies = db.execute("""
        SELECT * FROM emergency_cases
        WHERE status='Active'
        ORDER BY
            CASE severity WHEN 'Critical' THEN 1 WHEN 'Severe' THEN 2 ELSE 3 END,
            created_at ASC
    """).fetchall()
    db.close()
    return render_template("doctor_dashboard.html",
        today_appts=today_appts, upcoming=upcoming,
        total=total, total_patients=total_patients,
        my_emergencies=my_emergencies)

@app.route("/doctor/appointments")
def doctor_appointments():
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    db = get_db()
    appointments = db.execute("""
        SELECT a.*, u.name as pname, u.email as pemail, u.phone as pphone
        FROM appointments a JOIN users u ON a.patient_id=u.id
        WHERE a.doctor_id=? ORDER BY a.date DESC
    """, (session["doctor_id"],)).fetchall()
    db.close()
    return render_template("doctor_appointments.html", appointments=appointments)

@app.route("/doctor/update-status/<int:appt_id>", methods=["POST"])
def doctor_update_status(appt_id):
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    status = request.form["status"]
    notes  = request.form.get("notes","")
    db = get_db()
    db.execute("UPDATE appointments SET status=?, notes=? WHERE id=? AND doctor_id=?",
               (status, notes, appt_id, session["doctor_id"]))
    db.commit(); db.close()
    return redirect(url_for("doctor_appointments"))

@app.route("/doctor/add-record/<int:patient_id>", methods=["GET","POST"])
def doctor_add_record(patient_id):
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    db = get_db()
    if request.method == "POST":
        diagnosis    = request.form["diagnosis"].strip()
        prescription = request.form.get("prescription","").strip()
        notes        = request.form.get("notes","").strip()
        visit_date   = request.form.get("visit_date", "")
        db.execute("""
            INSERT INTO medical_records (patient_id, doctor_id, diagnosis, prescription, notes, visit_date)
            VALUES (?,?,?,?,?,?)
        """, (patient_id, session["doctor_id"], diagnosis, prescription, notes, visit_date))
        db.commit()
        # Get new record id + patient/doctor details for email
        record = db.execute("""
            SELECT mr.id, u.name as pname, u.email as pemail,
                   d.name as dname, d.speciality
            FROM medical_records mr
            JOIN users u ON mr.patient_id = u.id
            JOIN doctors d ON mr.doctor_id = d.id
            WHERE mr.patient_id=? AND mr.doctor_id=? AND mr.visit_date=?
            ORDER BY mr.id DESC LIMIT 1
        """, (patient_id, session["doctor_id"], visit_date)).fetchone()
        db.close()
        if record:
            try:
                send_prescription_email(
                    patient_email  = record["pemail"],
                    patient_name   = record["pname"],
                    doctor_name    = record["dname"],
                    speciality     = record["speciality"],
                    visit_date     = visit_date,
                    diagnosis      = diagnosis,
                    prescription   = prescription,
                    notes          = notes,
                    record_id      = record["id"]
                )
            except Exception as e:
                print(f"Prescription email error: {e}")
        return redirect(url_for("doctor_appointments"))
    patient = db.execute("SELECT * FROM users WHERE id=?", (patient_id,)).fetchone()
    db.close()
    return render_template("doctor_add_record.html", patient=patient)

@app.route("/doctor/patients")
def doctor_patients():
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    db = get_db()
    patients = db.execute("""
        SELECT DISTINCT u.id, u.name, u.email, u.phone, u.age, u.gender,
               COUNT(a.id) as visit_count,
               MAX(a.date) as last_visit
        FROM users u
        JOIN appointments a ON u.id = a.patient_id
        WHERE a.doctor_id=?
        GROUP BY u.id ORDER BY last_visit DESC
    """, (session["doctor_id"],)).fetchall()
    db.close()
    return render_template("doctor_patients.html", patients=patients)

# ══════════════════════════════════════════════════════════════
#  ADMIN ROUTES
# ══════════════════════════════════════════════════════════════

@app.route("/admin/login", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        email    = request.form["email"].strip()
        password = request.form["password"]
        db = get_db()
        a = db.execute("SELECT * FROM users WHERE email=? AND role='admin'", (email,)).fetchone()
        db.close()
        if a and check_password_hash(a["password"], password):
            session["user_id"] = a["id"]
            session["role"]    = "admin"
            session["name"]    = a["name"]
            return redirect(url_for("admin_dashboard"))
        return render_template("admin_login.html", error="Invalid credentials.")
    return render_template("admin_login.html")

@app.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    total_patients   = db.execute("SELECT COUNT(*) as c FROM users WHERE role='patient'").fetchone()["c"]
    total_doctors    = db.execute("SELECT COUNT(*) as c FROM doctors").fetchone()["c"]
    total_appts      = db.execute("SELECT COUNT(*) as c FROM appointments").fetchone()["c"]
    pending_appts    = db.execute("SELECT COUNT(*) as c FROM appointments WHERE status='Pending'").fetchone()["c"]
    active_emergency = db.execute("SELECT COUNT(*) as c FROM emergency_cases WHERE status='Active'").fetchone()["c"]
    recent_appts     = db.execute("""
        SELECT a.*, u.name as pname, d.name as dname
        FROM appointments a
        JOIN users u ON a.patient_id=u.id
        JOIN doctors d ON a.doctor_id=d.id
        ORDER BY a.created_at DESC LIMIT 8
    """).fetchall()
    recent_emergency = db.execute("""
        SELECT e.*, d.name as dname
        FROM emergency_cases e
        LEFT JOIN doctors d ON e.assigned_doctor_id=d.id
        WHERE e.status='Active'
        ORDER BY e.created_at DESC LIMIT 5
    """).fetchall()
    db.close()
    return render_template("admin_dashboard.html",
        total_patients=total_patients, total_doctors=total_doctors,
        total_appts=total_appts, pending_appts=pending_appts,
        active_emergency=active_emergency,
        recent_appts=recent_appts, recent_emergency=recent_emergency)

@app.route("/admin/doctors")
def admin_doctors():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    doctors = db.execute("SELECT * FROM doctors ORDER BY speciality, name").fetchall()
    db.close()
    return render_template("admin_doctors.html", doctors=doctors)

@app.route("/admin/add-doctor", methods=["GET","POST"])
def admin_add_doctor():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    if request.method == "POST":
        name       = request.form["name"].strip()
        email      = request.form["email"].strip()
        password   = request.form["password"]
        speciality = request.form["speciality"].strip()
        phone      = request.form.get("phone","").strip()
        available  = request.form.get("available","Mon-Sat").strip()
        time_start = request.form.get("time_start","09:00").strip()
        time_end   = request.form.get("time_end","17:00").strip()
        # Handle photo upload
        import os, uuid
        photo_filename = ""
        photo_file = request.files.get("photo")
        if photo_file and photo_file.filename:
            ext = os.path.splitext(photo_file.filename)[1].lower()
            if ext in [".jpg", ".jpeg", ".png", ".webp"]:
                photo_filename = uuid.uuid4().hex + ext
                upload_dir = os.path.join(os.path.dirname(__file__), "static", "images", "doctors")
                os.makedirs(upload_dir, exist_ok=True)
                photo_file.save(os.path.join(upload_dir, photo_filename))
        db = get_db()
        try:
            db.execute("""
                INSERT INTO doctors (name, email, password, speciality, phone, available, time_start, time_end, photo)
                VALUES (?,?,?,?,?,?,?,?,?)
            """, (name, email, generate_password_hash(password), speciality, phone, available, time_start, time_end, photo_filename))
            db.commit()
            db.close()
            return redirect(url_for("admin_doctors"))
        except Exception as e:
            db.close()
            return render_template("admin_add_doctor.html", error="Email already exists.")
    return render_template("admin_add_doctor.html")

@app.route("/admin/delete-doctor/<int:did>")
def admin_delete_doctor(did):
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    db.execute("DELETE FROM doctors WHERE id=?", (did,))
    db.commit(); db.close()
    return redirect(url_for("admin_doctors"))

@app.route("/admin/patients")
def admin_patients():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    patients = db.execute("""
        SELECT u.*, COUNT(a.id) as appt_count
        FROM users u LEFT JOIN appointments a ON u.id=a.patient_id
        WHERE u.role='patient' GROUP BY u.id ORDER BY u.name
    """).fetchall()
    db.close()
    return render_template("admin_patients.html", patients=patients)


@app.route("/admin/patient-records/<int:pid>")
def admin_patient_records(pid):
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    patient = db.execute("SELECT * FROM users WHERE id=? AND role='patient'", (pid,)).fetchone()
    records = db.execute("""
        SELECT mr.*, d.name as dname, d.speciality, d.phone as dphone
        FROM medical_records mr JOIN doctors d ON mr.doctor_id=d.id
        WHERE mr.patient_id=? ORDER BY mr.visit_date DESC
    """, (pid,)).fetchall()
    db.close()
    if not patient:
        return redirect(url_for("admin_patients"))
    return render_template("admin_patient_records.html", patient=patient, records=records)


# ─── PRINT PRESCRIPTION ────────────────────────────────────────────────────────
@app.route("/print/prescription/<int:record_id>")
def print_prescription(record_id):
    """Renders a clean, printable prescription page. Accessible by patient (own records) and admin."""
    role = session.get("role")
    if role not in ("patient", "admin"):
        return redirect(url_for("home"))
    db = get_db()
    record = db.execute("""
        SELECT mr.*, d.name as dname, d.speciality, d.phone as dphone,
               u.name as pname, u.age as page, u.gender as pgender,
               u.phone as pphone, u.address as paddress
        FROM medical_records mr
        JOIN doctors d ON mr.doctor_id = d.id
        JOIN users   u ON mr.patient_id = u.id
        WHERE mr.id=?
    """, (record_id,)).fetchone()
    db.close()
    if not record:
        return "Record not found", 404
    # Patients can only print their own records
    if role == "patient" and record["patient_id"] != session["user_id"]:
        return "Access denied", 403
    return render_template("print_prescription.html", r=record)


@app.route("/admin/delete-patient/<int:pid>")
def admin_delete_patient(pid):
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    # Delete all linked records first to avoid foreign key errors
    db.execute("DELETE FROM appointments    WHERE patient_id=?", (pid,))
    db.execute("DELETE FROM medical_records WHERE patient_id=?", (pid,))
    db.execute("DELETE FROM emergency_cases WHERE patient_name IN (SELECT name FROM users WHERE id=?)", (pid,))
    db.execute("DELETE FROM users           WHERE id=? AND role='patient'", (pid,))
    db.commit()
    db.close()
    return redirect(url_for("admin_patients"))

@app.route("/admin/appointments")
def admin_appointments():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    appointments = db.execute("""
        SELECT a.*, u.name as pname, d.name as dname, d.speciality
        FROM appointments a
        JOIN users u ON a.patient_id=u.id
        JOIN doctors d ON a.doctor_id=d.id
        ORDER BY a.date DESC
    """).fetchall()
    db.close()
    return render_template("admin_appointments.html", appointments=appointments)

@app.route("/admin/delete-appointment/<int:aid>")
def admin_delete_appointment(aid):
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    db.execute("DELETE FROM appointments WHERE id=?", (aid,))
    db.commit(); db.close()
    return redirect(url_for("admin_appointments"))

# ─── ADMIN CHANGE PASSWORD ────────────────────────────────────
@app.route("/admin/change-password", methods=["GET", "POST"])
def admin_change_password():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    if request.method == "POST":
        current  = request.form.get("current_password", "")
        new_pw   = request.form.get("new_password", "")
        confirm  = request.form.get("confirm_password", "")
        db = get_db()
        admin = db.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
        if not check_password_hash(admin["password"], current):
            flash("Current password is incorrect.", "error")
        elif len(new_pw) < 6:
            flash("New password must be at least 6 characters.", "error")
        elif new_pw != confirm:
            flash("New passwords do not match.", "error")
        else:
            db.execute("UPDATE users SET password=? WHERE id=?",
                       (generate_password_hash(new_pw), session["user_id"]))
            db.commit()
            flash("Password changed successfully! 🎉", "success")
        db.close()
    return render_template("admin_change_password.html")

# ─── CONTACT FORM ─────────────────────────────────────────────
@app.route("/contact", methods=["POST"])
def contact():
    name    = request.form.get("name", "").strip()
    email   = request.form.get("email", "").strip()
    phone   = request.form.get("phone", "").strip()
    message = request.form.get("message", "").strip()

    if not name or not email or not message:
        db = get_db()
        doctors = db.execute("SELECT id, name, speciality, available, time_start, time_end, photo FROM doctors ORDER BY speciality, name").fetchall()
        specialities = sorted(set(d["speciality"] for d in doctors))
        db.close()
        return render_template("home.html", doctors=doctors, specialities=specialities,
                               contact_error="Please fill in all required fields.",
                               contact_name=name, contact_email=email,
                               contact_phone=phone, contact_message=message)

    body = (
        f"New Contact Us message received on Careon HMS\n"
        f"{'='*50}\n\n"
        f"Name    : {name}\n"
        f"Email   : {email}\n"
        f"Phone   : {phone or 'Not provided'}\n\n"
        f"Message :\n{message}\n\n"
        f"{'='*50}\n"
        f"Reply directly to: {email}"
    )

    try:
        # Send notification to admin inbox
        send_email(EMAIL_ADDRESS, f"New Contact Message from {name} - Careon HMS", body)
        # Send confirmation to the person who contacted
        send_email(email, "We received your message - Careon HMS",
            f"Hi {name},\n\nThank you for reaching out to Careon!\n\n"
            f"We have received your message and will get back to you within 24-48 hours.\n\n"
            f"Your message:\n\"{message}\"\n\n"
            f"Best regards,\nThe Careon Team")
        db = get_db()
        doctors = db.execute("SELECT id, name, speciality, available, time_start, time_end, photo FROM doctors ORDER BY speciality, name").fetchall()
        specialities = sorted(set(d["speciality"] for d in doctors))
        db.close()
        return render_template("home.html", doctors=doctors, specialities=specialities,
                               contact_success=True)
    except Exception as e:
        print(f"Contact email error: {e}")
        db = get_db()
        doctors = db.execute("SELECT id, name, speciality, available, time_start, time_end, photo FROM doctors ORDER BY speciality, name").fetchall()
        specialities = sorted(set(d["speciality"] for d in doctors))
        db.close()
        return render_template("home.html", doctors=doctors, specialities=specialities,
                               contact_error="Failed to send message. Please try again later.",
                               contact_name=name, contact_email=email,
                               contact_phone=phone, contact_message=message)


# ─── FORGOT PASSWORD ──────────────────────────────────────────
import time as _time

@app.route("/forgot-password", methods=["GET","POST"])
def forgot_password():
    """Step 1 — enter email, choose role, send OTP."""
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        role  = request.form.get("role","patient")
        db = get_db()
        if role == "doctor":
            user = db.execute("SELECT * FROM doctors WHERE LOWER(email)=?", (email,)).fetchone()
        else:
            user = db.execute("SELECT * FROM users WHERE LOWER(email)=? AND role='patient'", (email,)).fetchone()
        if not user:
            db.close()
            return render_template("forgot_password.html",
                error="No account found with that email address.")
        otp     = str(random.randint(100000, 999999))
        expires = int(_time.time()) + 600   # 10 minutes
        if role == "doctor":
            db.execute("UPDATE doctors SET reset_otp=?, reset_expires=? WHERE id=?",
                       (otp, expires, user["id"]))
        else:
            db.execute("UPDATE users SET reset_otp=?, reset_expires=? WHERE id=?",
                       (otp, expires, user["id"]))
        db.commit(); db.close()

        html_body = f"""
        <div style="font-family:'Segoe UI',Arial,sans-serif;max-width:520px;margin:0 auto;background:#fff;border-radius:18px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
          <div style="background:linear-gradient(135deg,#0f2856,#1a4fa3,#0ea5e9);padding:28px 32px;">
            <p style="margin:0;font-size:20px;font-weight:800;color:#fff;">🏥 Careon HMS</p>
            <p style="margin:4px 0 0;font-size:13px;color:rgba(255,255,255,0.75);">Password Reset Request</p>
          </div>
          <div style="padding:28px 32px;">
            <p style="font-size:15px;font-weight:700;color:#0f172a;margin:0 0 8px;">Hi {user['name']},</p>
            <p style="color:#475569;font-size:14px;margin:0 0 24px;">We received a request to reset your password. Use the OTP below — it expires in <strong>10 minutes</strong>.</p>
            <div style="text-align:center;background:#f0f9ff;border:2px dashed #3b82f6;border-radius:14px;padding:24px;">
              <p style="margin:0 0 6px;font-size:12px;font-weight:700;color:#2563eb;text-transform:uppercase;letter-spacing:1.5px;">Your OTP</p>
              <p style="margin:0;font-size:38px;font-weight:800;color:#0f2856;letter-spacing:10px;">{otp}</p>
            </div>
            <p style="color:#94a3b8;font-size:12px;margin:20px 0 0;text-align:center;">If you did not request this, please ignore this email. Your password will remain unchanged.</p>
          </div>
        </div>"""
        send_email(email, "Your Careon Password Reset OTP", f"Your OTP is: {otp}\nIt expires in 10 minutes.", html_body=html_body)
        session["reset_email"] = email
        session["reset_role"]  = role
        return redirect(url_for("reset_otp_verify"))
    return render_template("forgot_password.html")

@app.route("/reset-otp", methods=["GET","POST"])
def reset_otp_verify():
    """Step 2 — verify OTP."""
    email = session.get("reset_email")
    role  = session.get("reset_role","patient")
    if not email:
        return redirect(url_for("forgot_password"))
    if request.method == "POST":
        entered = request.form.get("otp","").strip()
        db = get_db()
        if role == "doctor":
            user = db.execute("SELECT * FROM doctors WHERE LOWER(email)=?", (email,)).fetchone()
        else:
            user = db.execute("SELECT * FROM users WHERE LOWER(email)=? AND role='patient'", (email,)).fetchone()
        db.close()
        if not user:
            return render_template("reset_otp.html", error="Session expired. Please try again.")
        if str(user["reset_otp"]) != entered:
            return render_template("reset_otp.html", error="Incorrect OTP. Please try again.")
        if int(_time.time()) > int(user["reset_expires"]):
            return render_template("reset_otp.html", error="OTP has expired. Please request a new one.")
        session["reset_verified"] = True
        return redirect(url_for("reset_new_password"))
    return render_template("reset_otp.html")

@app.route("/reset-password", methods=["GET","POST"])
def reset_new_password():
    """Step 3 — set new password."""
    if not session.get("reset_verified"):
        return redirect(url_for("forgot_password"))
    email = session.get("reset_email")
    role  = session.get("reset_role","patient")
    if request.method == "POST":
        pw1 = request.form.get("password","").strip()
        pw2 = request.form.get("confirm","").strip()
        if len(pw1) < 6:
            return render_template("reset_new_password.html",
                error="Password must be at least 6 characters.")
        if pw1 != pw2:
            return render_template("reset_new_password.html",
                error="Passwords do not match.")
        hashed = generate_password_hash(pw1)
        db = get_db()
        if role == "doctor":
            db.execute("UPDATE doctors SET password=?, reset_otp='', reset_expires=0 WHERE LOWER(email)=?",
                       (hashed, email))
        else:
            db.execute("UPDATE users SET password=?, reset_otp='', reset_expires=0 WHERE LOWER(email)=? AND role='patient'",
                       (hashed, email))
        db.commit(); db.close()
        session.pop("reset_email", None)
        session.pop("reset_role",  None)
        session.pop("reset_verified", None)
        login_url = url_for("doctor_login") if role == "doctor" else url_for("patient_login")
        return render_template("reset_new_password.html", success=True, login_url=login_url)
    return render_template("reset_new_password.html")


# ─── LOGOUT ───────────────────────────────────────────────────
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ═══ EMERGENCY MANAGEMENT ═══════════════════════════════════════════════════════

@app.route("/admin/emergency")
def admin_emergency():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    db = get_db()
    active_cases = db.execute("""
        SELECT e.*, d.name as dname, d.speciality
        FROM emergency_cases e
        LEFT JOIN doctors d ON e.assigned_doctor_id = d.id
        WHERE e.status = 'Active'
        ORDER BY e.created_at DESC
    """).fetchall()
    resolved_cases = db.execute("""
        SELECT e.*, d.name as dname, d.speciality
        FROM emergency_cases e
        LEFT JOIN doctors d ON e.assigned_doctor_id = d.id
        WHERE e.status = 'Resolved'
        ORDER BY e.resolved_at DESC LIMIT 20
    """).fetchall()
    doctors = db.execute("SELECT id, name, speciality FROM doctors ORDER BY name").fetchall()
    db.close()
    return render_template("admin_emergency.html",
        active_cases=active_cases, resolved_cases=resolved_cases, doctors=doctors)


@app.route("/admin/emergency/resolve/<int:eid>", methods=["POST"])
def admin_resolve_emergency(eid):
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    notes     = request.form.get("notes", "")
    doctor_id = request.form.get("doctor_id", None)
    db = get_db()
    db.execute("""
        UPDATE emergency_cases
        SET status='Resolved', resolved_at=datetime('now'), notes=?, assigned_doctor_id=?
        WHERE id=?
    """, (notes, doctor_id or None, eid))
    db.commit()
    db.close()
    return redirect(url_for("admin_emergency"))


@app.route("/admin/emergency/assign/<int:eid>", methods=["POST"])
def admin_assign_emergency(eid):
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))
    doctor_id = request.form.get("doctor_id")
    db = get_db()
    db.execute("UPDATE emergency_cases SET assigned_doctor_id=? WHERE id=?", (doctor_id, eid))
    db.commit()

    # Fetch case + doctor details to send notification email
    case   = db.execute("SELECT * FROM emergency_cases WHERE id=?", (eid,)).fetchone()
    doctor = db.execute("SELECT name, email FROM doctors WHERE id=?", (doctor_id,)).fetchone()
    db.close()

    if doctor and case:
        body = (
            f"Dear {doctor['name']},\n\n"
            "You have been assigned an EMERGENCY CASE by the Careon admin.\n"
            "Please attend to this patient IMMEDIATELY — they take priority over all scheduled appointments.\n\n"
            f"  Patient Name    : {case['patient_name']}\n"
            f"  Phone           : {case['patient_phone'] or 'Not provided'}\n"
            f"  Address         : {case['patient_address'] or 'Not provided'}\n"
            f"  Severity        : {case['severity']}\n"
            f"  Symptoms        : {case['symptoms']}\n"
            f"  Reported at     : {case['created_at']}\n\n"
            "Log in to your Emergency Queue to view and attend:\n"
            "  http://localhost:5000/doctor/emergency\n\n"
            "Careon — Emergency Response System"
        )
        send_email(doctor["email"], f"🚨 Emergency Assigned to You — {case['patient_name']}", body)

    return redirect(url_for("admin_emergency"))


@app.route("/doctor/emergency")
def doctor_emergency():
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    db  = get_db()
    did = session["doctor_id"]
    # Show cases assigned to this doctor OR unassigned — all doctors can attend any emergency
    cases = db.execute("""
        SELECT e.*,
               d.name  AS assigned_doc_name,
               d.speciality AS assigned_doc_spec
        FROM   emergency_cases e
        LEFT JOIN doctors d ON e.assigned_doctor_id = d.id
        WHERE  e.status = 'Active'
        ORDER  BY
               CASE e.severity
                   WHEN 'Critical' THEN 1
                   WHEN 'Severe'   THEN 2
                   ELSE 3
               END,
               e.created_at ASC
    """).fetchall()
    db.close()
    return render_template("doctor_emergency.html", cases=cases, my_doctor_id=did)


@app.route("/doctor/emergency/attend/<int:eid>", methods=["POST"])
def doctor_attend_emergency(eid):
    if session.get("role") != "doctor":
        return redirect(url_for("doctor_login"))
    notes = request.form.get("notes", "")
    db = get_db()
    db.execute("""
        UPDATE emergency_cases
        SET status='Resolved', resolved_at=datetime('now'), notes=?, assigned_doctor_id=?
        WHERE id=?
    """, (notes, session["user_id"], eid))
    db.commit()
    db.close()
    return redirect(url_for("doctor_emergency"))


if __name__ == "__main__":
    app.run(debug=True)