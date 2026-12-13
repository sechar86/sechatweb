import sqlite3

connection = sqlite3.connect("sechat.db")
connection.execute("PRAGMA foreign_keys = ON")
connection.execute("""
    CREATE TABLE IF NOT EXISTS users (
        nickname TEXT PRIMARY KEY NOT NULL,
        password_hash TEXT NOT NULL
    )
""")
connection.execute("""
    CREATE TABLE IF NOT EXISTS rooms (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    owner TEXT NOT NULL,
    FOREIGN KEY (owner) REFERENCES users (nickname)
    )
    """)
connection.execute("""
    CREATE TABLE IF NOT EXISTS room_members (
    room_id INTEGER NOT NULL,
    nickname TEXT NOT NULL,
    PRIMARY KEY (room_id, nickname),
    FOREIGN KEY (room_id) REFERENCES rooms (id),
    FOREIGN KEY (nickname) REFERENCES users (nickname)
    )
""")

connection.commit()
connection.close()
