from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse
from pwdlib import PasswordHash
from fastapi import Cookie
from fastapi.responses import RedirectResponse
from fastapi import WebSocket
from fastapi.templating import Jinja2Templates
from fastapi import Request
from database import user_exists, get_password_hash, create_user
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
    users_exists = user_exists(nickname)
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
def register(nickname: str = Form(...),
             password: str = Form(...)):
    hashed_password = password_hash.hash(password)
    user_created = create_user(nickname, hashed_password)
    if user_created:
        return create_session(nickname)
    else:
        raise HTTPException(
        status_code=409,
        detail="Нікнейм вже зайнятий"
        )




@app.post("/login")
def login(request: Request,
          nickname: str = Form(...),
          password: str = Form(...)
          ):
    stored_hash = get_password_hash(nickname)
    if stored_hash is not None and password_hash.verify(password, stored_hash):
        return create_session(nickname)
    else:
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            status_code=401,
            context={"nickname": nickname,
                     "error": "Неправильний нікнейм або пароль"}
        )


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
