from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse
import sqlite3
from pwdlib import PasswordHash
from fastapi import Cookie
from fastapi.responses import RedirectResponse
from fastapi import WebSocket
from fastapi.templating import Jinja2Templates
from fastapi import Request
from sessions import create_session, get_valid_session, delete_session

app = FastAPI()
templates = Jinja2Templates(directory="templates")
password_hash = PasswordHash.recommended()


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


@app.post("/nickname")
def receive_nickname(request: Request,
                     nickname: str = Form(...)):
    connection = sqlite3.connect("sechat.db")
    row = connection.execute("SELECT nickname FROM users WHERE nickname = ?", (nickname,), ).fetchone()
    connection.close()
    users_exists = row is not None
    if not users_exists:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"nickname": nickname}
        )
    else:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"nickname": nickname}
        )


@app.post("/register")
def register(nickname: str = Form(...), password: str = Form(...)):
    hashed_password = password_hash.hash(password)
    connection = sqlite3.connect("sechat.db")
    try:
        connection.execute("INSERT INTO users (nickname, password_hash) VALUES (?, ?)",
                           (nickname, hashed_password), )
        connection.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Нікнейм вже зайнятий"
        )
    finally:
        connection.close()
    return create_session(nickname)


@app.post("/login")
def login(nickname: str = Form(...),
          password: str = Form(...)
          ):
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
            return create_session(nickname)
        else:
            raise HTTPException(
                status_code=401,
                detail="Неправильний нікнейм або пароль"
            )
    finally:
        connection.close()


@app.get("/chat", response_class=HTMLResponse)
def chat(request: Request, session_id: str | None = Cookie(None)):
    session = get_valid_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Доступ заборонено"
        )
    else:
        return templates.TemplateResponse(
            request=request,
            name="chat.html",
            context={
                "nickname": session["nickname"]
            }
        )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_text("Вітаємо у WebSocket SeChat!")
    await websocket.close()


@app.post("/logout")
def logout(session_id: str | None = Cookie(None)):
    delete_session(session_id)
    response = RedirectResponse(
        url="/",
        status_code=303
    )
    response.delete_cookie(key="session_id")
    return response
