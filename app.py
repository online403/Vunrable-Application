from flask import Flask, request, jsonify, render_template
import sqlite3
import hashlib

app = Flask(__name__)
DB = 'ctf.db'

# ------------------
# Database helpers
# ------------------

def get_db():
    return sqlite3.connect(DB)


def init_db():
    db = get_db()
    cur = db.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE,
        password TEXT,
        reset_token TEXT
    )
    """)

    # Insert demo users
    users = [
        ('victim@ctf.local', hashlib.md5(b'Password123').hexdigest(), 'RESETME123'),
        ('admin@ctf.local', hashlib.md5(b'AdminPass1').hexdigest(), 'ADMINRESET'),
        ('user1@ctf.local', hashlib.md5(b'Welcome123').hexdigest(), 'USER1TOKEN'),
        ('user2@ctf.local', hashlib.md5(b'LetMeIn123').hexdigest(), 'USER2TOKEN'),
    ]

    for u in users:
        cur.execute(
            "INSERT OR IGNORE INTO users (email, password, reset_token) VALUES (?, ?, ?)",
            u
        )

    db.commit()
    db.close()

# ------------------
# Frontend route
# ------------------

@app.route('/', methods=['GET'])
def index():
    return render_template('reset.html')

# ------------------
# Vulnerable reset endpoint
# ------------------

@app.route('/reset-password', methods=['POST'])
def reset_password():
    data = request.json

    email = data['email']
    token = data['token']
    new_password = data['new_password']

    db = get_db()
    cur = db.cursor()

    cur.execute("SELECT id, reset_token FROM users WHERE email = ?", (email,))
    row = cur.fetchone()

    if not row:
        return jsonify({'error': 'User does not exist'}), 404

    user_id, stored_token = row

    if token == stored_token:
        hashed_pw = hashlib.md5(new_password.encode()).hexdigest()
        cur.execute("UPDATE users SET password = ? WHERE id = ?", (hashed_pw, user_id))
        db.commit()
        return jsonify({'success': True})

    return jsonify({'error': 'Invalid token'}), 401

# ------------------
# Debug endpoint
# ------------------

@app.route('/debug/users', methods=['GET'])
def debug_users():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT email, password, reset_token FROM users")
    return jsonify(cur.fetchall())

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
