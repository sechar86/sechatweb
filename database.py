import sqlite3


def user_exists(nickname):
    connection = sqlite3.connect("sechat.db")
    try:
        row = connection.execute("SELECT nickname FROM users WHERE nickname = ?", (nickname,), ).fetchone()
    finally:
        connection.close()
    return row is not None


def get_password_hash(nickname):
    connection = sqlite3.connect("sechat.db")
    try:
        row = connection.execute("SELECT password_hash FROM users WHERE nickname = ?", (nickname,)).fetchone()
    finally:
        connection.close()
    if row is not None:
        return row[0]
    else:
        return None


def create_user(nickname, hashed_password):
    connection = sqlite3.connect("sechat.db")
    try:
        connection.execute("INSERT INTO users (nickname, password_hash) VALUES (?, ?)",
                           (nickname, hashed_password), )
        connection.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        connection.close()
