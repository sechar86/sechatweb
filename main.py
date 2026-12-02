from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse
import sqlite3
from pwdlib import PasswordHash
from html import escape
app = FastAPI()
password_hash = PasswordHash.recommended()
@app.get("/", response_class=HTMLResponse)
def home():
    return """
        <h1>SeChat</h1>
        <form action="/nickname" method="post">
            <label for="nickname">Нікнейм</label>
            <input id="nickname" name="nickname" type="text" required>
            <button type="submit">Продовжити</button>
        </form>
    """


@app.post("/nickname")
def receive_nickname(nickname: str = Form(...)):
    connection = sqlite3.connect("sechat.db")
    row = connection.execute("SELECT nickname FROM users WHERE nickname = ?", (nickname,),).fetchone()
    connection.close()
    users_exists = row is not None
    if not users_exists:
        return HTMLResponse(register_user(nickname))
    else:
        return  HTMLResponse(login_user(nickname))


@app.post("/register")
def register(nickname: str = Form(...), password: str = Form(...)):
    hashed_password = password_hash.hash(password)
    connection = sqlite3.connect("sechat.db")
    try:
        connection.execute("INSERT INTO users (nickname, password_hash) VALUES (?, ?)",
    (nickname,hashed_password),)
        connection.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Нікнейм вже зайнятий"
        )
    finally:
        connection.close()
    return {"nickname": nickname, "registered": True}


@app.post("/login")
def login(nickname: str = Form(...), password: str = Form(...)):
    connection = sqlite3.connect("sechat.db")
    try:
        row = connection.execute("SELECT password_hash FROM users WHERE nickname = ?", (nickname,)).fetchone()
        if row is None:
            raise HTTPException(
                status_code=401,
                detail="Неправильний нікнейм або пароль"
            )
        verify = password_hash.verify(password, row[0])
        if verify:
            return 	{"authenticated": True}
        else:
            raise HTTPException(
                status_code=401,
                detail="Неправильний нікнейм або пароль"
            )
    finally:
        connection.close()

def register_user(nickname):
    return f"""
    <h2>Створіть пароль</h2>
    <form action="/register" method="post">
     <label for="password">Пароль</label>
     <input type="hidden" name="nickname" value="{escape(nickname)}">
     <input id="password" name="password" type="password" required>
    <button type="submit">Зареєструватися</button>
    </form>
"""


def login_user(nickname):
    return f"""
    <h2>Введіть пароль</h2>
    <form action="/login" method="post">
     <label for="password">Пароль</label>
     <input type="hidden" name="nickname" value="{escape(nickname)}">
     <input id="password" name="password" type="password" required>
    <button type="submit">Увійти</button>
    </form>
"""



