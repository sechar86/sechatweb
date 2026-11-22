import sqlite3

connection = sqlite3.connect("sechat.db")
connection.execute("""
    CREATE TABLE IF NOT EXISTS users (
        nickname TEXT PRIMARY KEY NOT NULL,
        password_hash TEXT NOT NULL
    )
""")
connection.commit()
connection.close()