import sqlite3
from typing import Dict, Optional

DB_NAME = "characters.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS characters (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_type TEXT NOT NULL,
            health_points INTEGER NOT NULL,
            experience_points INTEGER NOT NULL
        );
    """)
    conn.commit()
    conn.close()
