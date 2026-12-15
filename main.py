from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi import Cookie
from fastapi.responses import RedirectResponse
from fastapi import WebSocket
from fastapi.templating import Jinja2Templates
from fastapi import Request
from database import user_exists, create_room, get_user_rooms, get_room_for_user, add_room_member
from auth import authenticate_user, register_user
from sessions import create_session, get_valid_session, delete_session
from websocket_handler import handle_websocket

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
            context={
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
        rooms = get_user_rooms(session["nickname"])
        return templates.TemplateResponse(
            request=request,
            name="chat.html",
            context={
                "nickname": session["nickname"],
                "rooms": rooms,
                "room_name": "Загальний чат",
                "ws_path": "/ws",
                "is_owner": False
            }
        )


@app.post("/rooms/create")
def create_room_endpoint(
        name: str = Form(...),
        session_id: str | None = Cookie(None)
):
    """Створює приватну кімнату для автентифікованого користувача.
    Перевіряє сесію та назву кімнати перед її створенням.
    """
    session = get_valid_session(session_id)

    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Доступ заборонено"
        )
    name = name.strip()

    if not name:
        raise HTTPException(
            status_code=400,
            detail="Назва кімнати не може бути порожньою"
        )
    owner = session["nickname"]
    room_id = create_room(name, owner)
    return RedirectResponse(
        url="/chat",
        status_code=303
    )


@app.get("/rooms/{room_id}")
def room_page(
        request: Request,
        room_id: int,
        session_id: str | None = Cookie(None)):
    """Відображає сторінку приватної кімнати.
    Перевіряє дійсність сесії та наявність доступу до кімнати.
    """
    session = get_valid_session(session_id)

    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Доступ заборонено"
        )

    nickname = session["nickname"]
    room = get_room_for_user(room_id, nickname)
    if room is None:
        raise HTTPException(
            status_code=403,
            detail="Ви не маєте доступу до цієї кімнати"
        )
    else:
        rooms = get_user_rooms(nickname)

        return templates.TemplateResponse(
            request=request,
            name="chat.html",
            context={
                "nickname": nickname,
                "rooms": rooms,
                "room_name": room[1],
                "ws_path": f"/ws/rooms/{room_id}",
                "current_room_id": room_id,
                "is_owner": room[2] == nickname
            }
        )


@app.post("/rooms/{room_id}/invite")
def invite_user(
        room_id: int,
        invited_nickname: str = Form(...),
        session_id: str | None = Cookie(None)
):
    """Додає запрошеного користувача до приватної кімнати.
    Перевіряє права власника кімнати та існування користувача.
    """
    session = get_valid_session(session_id)
    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Доступ заборонено"
        )

    nickname = session["nickname"]
    room = get_room_for_user(room_id, nickname)
    if room is None or room[2] != nickname:
        raise HTTPException(
            status_code=403,
            detail="Тільки власник кімнати може запрошувати користувачів"
        )
    invited_nickname = invited_nickname.strip()
    if not user_exists(invited_nickname):
        raise HTTPException(
            status_code=404,
            detail="Користувача не знайдено"
        )
    if not add_room_member(room_id, invited_nickname):
        raise HTTPException(
            status_code=409,
            detail="Не вдалося додати користувача до кімнати"
        )
    else:
        return RedirectResponse(
            url=f"/rooms/{room_id}",
            status_code=303
        )


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Обробляє WebSocket-підключення до загального чату."""
    await handle_websocket(websocket)


@app.websocket("/ws/rooms/{room_id}")
async def room_websocket_endpoint(websocket: WebSocket, room_id: int):
    """Обробляє WebSocket-підключення до приватної кімнати."""
    await handle_websocket(websocket, room_id)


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
