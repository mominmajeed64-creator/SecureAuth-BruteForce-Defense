from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
import hashlib
import os
import time
 
app = Flask(__name__)
app.secret_key = "supersecretkey_change_this"
 
DB_PATH = "database.db"
 
# ─────────────────────────────────────────────
#  Database Setup
# ─────────────────────────────────────────────
 
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
 
def init_db():
    conn = get_db()
    c = conn.cursor()
 
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL
        )
    """)
 
    c.execute("""
        CREATE TABLE IF NOT EXISTS login_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            ip_address TEXT NOT NULL,
            attempt_time REAL NOT NULL,
            success INTEGER DEFAULT 0
        )
    """)
 
    c.execute("""
        CREATE TABLE IF NOT EXISTS locked_accounts (
            username TEXT PRIMARY KEY,
            locked_until REAL NOT NULL
        )
    """)
 
    conn.commit()
    conn.close()
 
# ─────────────────────────────────────────────
#  Password Hashing (SHA-256 + Salt)
# ─────────────────────────────────────────────
 
def generate_salt():
    return os.urandom(16).hex()
 
def hash_password(password, salt):
    combined = salt + password
    return hashlib.sha256(combined.encode()).hexdigest()
 
# ─────────────────────────────────────────────
#  Seed Test Users
# ─────────────────────────────────────────────
 
def seed_users():
    test_users = [
        ("momin",   "momin123"),
        ("faizan",     "faizan123"),
        ("noshad", "noshad123"),
        ("ali",   "ali123"),
        ("hamza",     "hamza123"),
    ]
    conn = get_db()
    c = conn.cursor()
    for username, password in test_users:
        existing = c.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
        if not existing:
            salt = generate_salt()
            pw_hash = hash_password(password, salt)
            c.execute("INSERT INTO users (username, password_hash, salt) VALUES (?,?,?)",
                      (username, pw_hash, salt))
    conn.commit()
    conn.close()
 
# ─────────────────────────────────────────────
#  Rate Limiting / Lockout
# ─────────────────────────────────────────────
 
LOCKOUT_THRESHOLD = 5
LOCKOUT_DURATION  = 60
WINDOW_SECONDS    = 120
 
def is_locked(username):
    conn = get_db()
    row = conn.execute("SELECT locked_until FROM locked_accounts WHERE username=?", (username,)).fetchone()
    conn.close()
    if row:
        if time.time() < row["locked_until"]:
            return True, row["locked_until"]
        else:
            conn = get_db()
            conn.execute("DELETE FROM locked_accounts WHERE username=?", (username,))
            conn.commit()
            conn.close()
    return False, None
 
def count_recent_failures(username, ip):
    conn = get_db()
    since = time.time() - WINDOW_SECONDS
    count = conn.execute(
        "SELECT COUNT(*) as cnt FROM login_attempts WHERE username=? AND ip_address=? AND success=0 AND attempt_time>?",
        (username, ip, since)
    ).fetchone()["cnt"]
    conn.close()
    return count
 
def record_attempt(username, ip, success):
    conn = get_db()
    conn.execute("INSERT INTO login_attempts (username, ip_address, attempt_time, success) VALUES (?,?,?,?)",
                 (username, ip, time.time(), 1 if success else 0))
    conn.commit()
    conn.close()
 
def lock_account(username):
    conn = get_db()
    locked_until = time.time() + LOCKOUT_DURATION
    conn.execute("INSERT OR REPLACE INTO locked_accounts (username, locked_until) VALUES (?,?)",
                 (username, locked_until))
    conn.commit()
    conn.close()
 
# ─────────────────────────────────────────────
#  Routes
# ─────────────────────────────────────────────
 
@app.route("/")
def index():
    return redirect(url_for("login"))
 
# ── LOGIN ──
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    locked = False
 
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        ip       = request.remote_addr
 
        locked_status, until = is_locked(username)
        if locked_status:
            remaining = int(until - time.time())
            error  = f"Account locked! Try again in {remaining} seconds."
            locked = True
            return render_template("login.html", error=error, locked=locked)
 
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        conn.close()
 
        if user:
            pw_hash = hash_password(password, user["salt"])
            if pw_hash == user["password_hash"]:
                record_attempt(username, ip, success=True)
                session["username"] = username
                return redirect(url_for("dashboard"))
            else:
                record_attempt(username, ip, success=False)
                fails = count_recent_failures(username, ip)
                if fails >= LOCKOUT_THRESHOLD:
                    lock_account(username)
                    error  = f"Too many failed attempts! Account locked for {LOCKOUT_DURATION} seconds."
                    locked = True
                else:
                    left  = LOCKOUT_THRESHOLD - fails
                    error = f"Wrong password. {left} attempt(s) left before lockout."
        else:
            record_attempt(username, ip, success=False)
            error = "Username not found."
 
    return render_template("login.html", error=error, locked=locked)
 
# ── SIGNUP ──
@app.route("/signup", methods=["GET", "POST"])
def signup():
    error   = None
    success = None
 
    if request.method == "POST":
        username  = request.form.get("username", "").strip()
        password  = request.form.get("password", "")
        password2 = request.form.get("password2", "")
 
        if not username or not password:
            error = "Please enter both username and password."
        elif len(username) < 3:
            error = "Username must be at least 3 characters long."
        elif len(password) < 4:
            error = "Password must be at least 3 characters long."
        elif password != password2:
            error = "Passwords mismatch. Please try again."
        else:
            conn = get_db()
            existing = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            conn.close()
 
            if existing:
                error = f"Username '{username}' This name is not available. Please select another."
            else:
                salt    = generate_salt()
                pw_hash = hash_password(password, salt)
                conn    = get_db()
                conn.execute("INSERT INTO users (username, password_hash, salt) VALUES (?,?,?)",
                             (username, pw_hash, salt))
                conn.commit()
                conn.close()
                success = "Your account has been created. Please log in."
 
    return render_template("signup.html", error=error, success=success)
 
# ── DASHBOARD ──
@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", username=session["username"])
 
# ── LOGOUT ──
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))
 
# ── ADMIN ──
@app.route("/admin/users")
def admin_users():
    conn     = get_db()
    users    = conn.execute("SELECT username, password_hash, salt FROM users").fetchall()
    attempts = conn.execute("SELECT * FROM login_attempts ORDER BY attempt_time DESC LIMIT 50").fetchall()
    conn.close()
    return render_template("admin.html", users=users, attempts=attempts)
 
@app.route("/admin/reset-lockout/<username>")
def reset_lockout(username):
    conn = get_db()
    conn.execute("DELETE FROM locked_accounts WHERE username=?", (username,))
    conn.commit()
    conn.close()
    return f"Lockout cleared for {username}. <a href='/login'>Go to Login</a>"
 
# ── API ──
@app.route("/api/login", methods=["POST"])
def api_login():
    data     = request.get_json()
    username = data.get("username", "")
    password = data.get("password", "")
    ip       = request.remote_addr
 
    locked, until = is_locked(username)
    if locked:
        return jsonify({"success": False, "message": "locked"}), 429
 
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
 
    if user:
        pw_hash = hash_password(password, user["salt"])
        if pw_hash == user["password_hash"]:
            record_attempt(username, ip, success=True)
            return jsonify({"success": True, "message": "Login successful"})
        else:
            record_attempt(username, ip, success=False)
            fails = count_recent_failures(username, ip)
            if fails >= LOCKOUT_THRESHOLD:
                lock_account(username)
                return jsonify({"success": False, "message": "locked"}), 429
            return jsonify({"success": False, "message": "wrong_password"})
    return jsonify({"success": False, "message": "user_not_found"})
 
 
if __name__ == "__main__":
    init_db()
    seed_users()
    print("✅ Database initialized with test users")
    print("🚀 Server running at http://127.0.0.1:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)