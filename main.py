from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi import Cookie
from fastapi.responses import RedirectResponse
from fastapi import WebSocket
from fastapi.templating import Jinja2Templates
from fastapi import Request
from database import user_exists
from auth import authenticate_user, register_user
from sessions import create_session, get_valid_session, delete_session

app = FastAPI()
templates = Jinja2Templates(directory="templates")



@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    """Відображає початкову сторінку введення нікнейму."""
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )


@app.post("/nickname")
def receive_nickname(request: Request,
                     nickname: str = Form(...)):
    """Перевіряє наявність користувача в БД та відображає
    сторінку входу або реєстрації.
    """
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
def register(request: Request,
             nickname: str = Form(...),
             password: str = Form(...)):
    """Реєструє нового користувача та створює його сесію.
    Повертає HTTP 409, якщо нікнейм вже зайнятий.
    """

    if register_user(nickname, password):
        return create_session(nickname)
    else:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            status_code=409,
            context={"nickname": nickname,
                     "error": "Нікнейм став кимось зайнятий, створіть новий"}
        )


@app.post("/login")
def login(request: Request,
          nickname: str = Form(...),
          password: str = Form(...)
          ):
    """Перевіряє облікові дані та створює сесію.
    При невдалій автентифікації повертає HTTP 401.
    """
    if authenticate_user(nickname, password):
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
    """Перевіряє сесію та відображає сторінку чату
    для автентифікованого користувача.
    """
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
    """Приймає тестове WebSocket-з'єднання,
    надсилає привітання та закриває з'єднання.
    """
    await websocket.accept()
    await websocket.send_text("Вітаємо у WebSocket SeChat!")
    await websocket.close()


@app.post("/logout")
def logout(session_id: str | None = Cookie(None)):
    """Видаляє сесію та cookie користувача,
    після чого перенаправляє на початкову сторінку.
    """
    delete_session(session_id)
    response = RedirectResponse(
        url="/",
        status_code=303
    )
    response.delete_cookie(key="session_id")
    return response
