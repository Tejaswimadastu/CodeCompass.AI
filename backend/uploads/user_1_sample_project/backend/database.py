import sqlite3

def connect_db():
    """Establishes database connection."""
    return sqlite3.connect("app.db")
