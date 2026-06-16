import sqlite3

from werkzeug.security import generate_password_hash

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# Users table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    password TEXT
)
""")

# Projects table (for later)
cursor.execute("""
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    title TEXT,
    description TEXT,
    tech_stack TEXT,
    category TEXT,
    image_filename TEXT,
    github_link TEXT,
    demo_link TEXT,
    looking_for_collab INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# Collaboration requests table
cursor.execute("""
CREATE TABLE IF NOT EXISTS collab_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER,
    sender_id INTEGER,
    owner_id INTEGER,
    message TEXT,
    status TEXT DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

# Seed or normalize the referenced demo account so the documented credentials work.
cursor.execute("SELECT id FROM users WHERE email=?", ("divyarajsinhrana0081@gmail.com",))
demo_user = cursor.fetchone()
demo_password = generate_password_hash("abcd123")

if demo_user:
    cursor.execute(
        "UPDATE users SET name=?, password=? WHERE email=?",
        ("devv", demo_password, "divyarajsinhrana0081@gmail.com"),
    )
else:
    cursor.execute(
        "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
        ("devv", "divyarajsinhrana0081@gmail.com", demo_password),
    )

conn.commit()
conn.close()

print("Database created successfully!")