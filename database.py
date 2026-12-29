import os
import sqlite3

DB = os.path.join(os.path.dirname(__file__), "codefix.db")

def get_db():
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    return connection

def init_db():
    connection = get_db()
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS submissions(
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            title TEXT,
            code TEXT,
            error_category TEXT,
            severity TEXT,
            message TEXT,
            hint TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
    """)
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(submissions)")}
    if "code_level" not in columns:
        connection.execute("ALTER TABLE submissions ADD COLUMN code_level TEXT DEFAULT 'Normal'")
    connection.commit()
    connection.close()
