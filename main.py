from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse
import sqlite3
from pwdlib import PasswordHash
import secrets
from fastapi import Cookie
from fastapi.responses import RedirectResponse
import time
from fastapi import WebSocket
from fastapi.templating import Jinja2Templates
from fastapi import Request

SESSION_LIFETIME = 24 * 60 * 60

app = FastAPI()
templates = Jinja2Templates(directory="templates")
password_hash = PasswordHash.recommended()
sessions = {}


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
    session = sessions.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Доступ заборонено"
        )
    elif time.time() >= session["expires_at"]:
        sessions.pop(session_id, None)
        raise HTTPException(
            status_code=401,
            detail="Термін дії сесії закінчився"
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
    sessions.pop(session_id, None)
    response = RedirectResponse(
        url="/",
        status_code=303
    )
    response.delete_cookie(key="session_id")
    return response


def create_session(nickname):
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = {
        "nickname": nickname,
        "expires_at": time.time() + SESSION_LIFETIME
    }

    response = RedirectResponse(
        url="/chat",
        status_code=303
    )

    response.set_cookie(
        key="session_id",
        value=session_id,
        httponly=True,
        samesite="lax",
        max_age=SESSION_LIFETIME
    )
    return response
