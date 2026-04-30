import sqlite3

DB = "hms.db"

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT NOT NULL DEFAULT '',
            email    TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            phone    TEXT DEFAULT '',
            dob      TEXT DEFAULT '',
            gender   TEXT DEFAULT '',
            age      TEXT DEFAULT '',
            address  TEXT DEFAULT '',
            role     TEXT NOT NULL DEFAULT 'patient'
        );

        CREATE TABLE IF NOT EXISTS doctors (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            email      TEXT UNIQUE NOT NULL,
            password   TEXT NOT NULL,
            speciality TEXT NOT NULL,
            phone      TEXT DEFAULT '',
            available  TEXT DEFAULT 'Mon-Sat',
            time_start TEXT DEFAULT '09:00',
            time_end   TEXT DEFAULT '17:00'
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id   INTEGER NOT NULL,
            doctor_id    INTEGER NOT NULL,
            date         TEXT NOT NULL,
            time_slot    TEXT DEFAULT '',
            reason       TEXT DEFAULT '',
            status       TEXT DEFAULT 'Pending',
            notes        TEXT DEFAULT '',
            is_emergency INTEGER DEFAULT 0,
            priority     TEXT DEFAULT 'Normal',
            created_at   TEXT DEFAULT (datetime('now')),
            FOREIGN KEY(patient_id) REFERENCES users(id),
            FOREIGN KEY(doctor_id)  REFERENCES doctors(id)
        );

        CREATE TABLE IF NOT EXISTS medical_records (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL,
            doctor_id  INTEGER NOT NULL,
            diagnosis  TEXT NOT NULL,
            prescription TEXT DEFAULT '',
            notes      TEXT DEFAULT '',
            visit_date TEXT DEFAULT (date('now')),
            FOREIGN KEY(patient_id) REFERENCES users(id),
            FOREIGN KEY(doctor_id)  REFERENCES doctors(id)
        );

        CREATE TABLE IF NOT EXISTS email_verifications (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            email       TEXT NOT NULL,
            token       TEXT UNIQUE NOT NULL,
            is_verified INTEGER DEFAULT 0,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS otp_verifications (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            email      TEXT NOT NULL,
            otp        TEXT NOT NULL,
            is_used    INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS otp_verifications (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            email       TEXT NOT NULL,
            otp         TEXT NOT NULL,
            is_used     INTEGER DEFAULT 0,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS emergency_cases (
            id                 INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_name       TEXT NOT NULL,
            patient_phone      TEXT DEFAULT '',
            patient_address    TEXT DEFAULT '',
            patient_age        TEXT DEFAULT '',
            patient_gender     TEXT DEFAULT '',
            symptoms           TEXT NOT NULL,
            severity           TEXT DEFAULT 'Critical',
            status             TEXT DEFAULT 'Active',
            assigned_doctor_id INTEGER,
            notes              TEXT DEFAULT '',
            created_at         TEXT DEFAULT (datetime('now')),
            resolved_at        TEXT DEFAULT '',
            FOREIGN KEY(assigned_doctor_id) REFERENCES doctors(id)
        );
    """)

    # Safe migrations for existing databases — add columns if they don't exist
    migrations = [
        ("users",           "age",              "TEXT DEFAULT ''"),
        ("doctors",         "time_start",       "TEXT DEFAULT '09:00'"),
        ("doctors",         "time_end",         "TEXT DEFAULT '17:00'"),
        ("appointments",    "is_emergency",     "INTEGER DEFAULT 0"),
        ("appointments",    "priority",         "TEXT DEFAULT 'Normal'"),
        ("emergency_cases", "patient_address",  "TEXT DEFAULT ''"),
        ("emergency_cases", "patient_age",      "TEXT DEFAULT ''"),
        ("emergency_cases", "patient_gender",   "TEXT DEFAULT ''"),
        ("doctors",         "photo",            "TEXT DEFAULT ''"),
        ("users",           "photo",            "TEXT DEFAULT ''"),
        ("users",           "reset_otp",        "TEXT DEFAULT ''"),
        ("users",           "reset_expires",    "INTEGER DEFAULT 0"),
        ("doctors",         "reset_otp",        "TEXT DEFAULT ''"),
        ("doctors",         "reset_expires",    "INTEGER DEFAULT 0"),
    ]
    for table, col, col_def in migrations:
        try:
            c.execute(f"ALTER TABLE {table} ADD COLUMN {col} {col_def}")
        except Exception:
            pass  # Column already exists — safe to ignore

    # Seed default admin if not exists
    c.execute("SELECT id FROM users WHERE role='admin' LIMIT 1")
    if not c.fetchone():
        from werkzeug.security import generate_password_hash
        c.execute(
            "INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
            ("Admin", "admin@gmail.com", generate_password_hash("admin123"), "admin")
        )

    conn.commit()
    conn.close()
