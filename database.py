import sqlite3


def user_exists(nickname):
    """Перевіряє наявність користувача в базі даних.
    Повертає True, якщо користувач існує, інакше False.
    """
    connection = sqlite3.connect("sechat.db")
    try:
        row = connection.execute("SELECT nickname FROM users WHERE nickname = ?", (nickname,), ).fetchone()
    finally:
        connection.close()
    return row is not None


def get_password_hash(nickname):
    """Повертає хеш пароля користувача або None,
    якщо користувача немає в базі даних.
    """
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
    """Зберігає нового користувача та хеш його пароля в БД.
    Повертає True при успішному створенні або False
    при порушенні обмежень цілісності БД.
    """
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


def create_room(name: str, owner: str):
    """Створює кімнату в базі даних і додає її власника
    до списку учасників. Повертає ідентифікатор кімнати.
    """
    connection = sqlite3.connect("sechat.db")
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        cursor = connection.execute("INSERT INTO rooms (name, owner) VALUES (?, ?)", (name, owner))
        room_id = cursor.lastrowid
        connection.execute("INSERT INTO room_members (room_id, nickname) VALUES (?, ?)", (room_id, owner))
        connection.commit()
        return room_id
    finally:
        connection.close()


def get_user_rooms(nickname: str):
    connection = sqlite3.connect("sechat.db")
    try:
        """Повертає список кімнат, учасником яких є користувач."""
        rows = connection.execute("""
            SELECT rooms.id, rooms.name
            FROM rooms
            JOIN room_members ON rooms.id = room_members.room_id
            WHERE room_members.nickname = ?
        """, (nickname,)).fetchall()
        return rows
    finally:
        connection.close()


def get_room_for_user(room_id: int, nickname: str):
    """Повертає інформацію про кімнату, якщо користувач є її учасником.
    Якщо доступ відсутній, повертає None.
    """
    connection = sqlite3.connect("sechat.db")
    try:
        row = connection.execute("""
            SELECT rooms.id, rooms.name, rooms.owner
            FROM rooms
            JOIN room_members ON rooms.id = room_members.room_id
            WHERE rooms.id = ? AND room_members.nickname = ?
        """, (room_id, nickname)).fetchone()
        return row
    finally:
        connection.close()


def add_room_member(room_id: int, nickname: str):
    """Додає користувача до списку учасників кімнати.
    Повертає True при успішному додаванні або False
    при порушенні обмежень цілісності бази даних.
    """
    connection = sqlite3.connect("sechat.db")
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        connection.execute("""INSERT INTO room_members (room_id, nickname) VALUES (?, ?)""", (room_id, nickname))
        connection.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        connection.close()
