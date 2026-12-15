import secrets
import time
from fastapi.responses import RedirectResponse

SESSION_LIFETIME = 24 * 60 * 60

sessions = {}


def generate_unique_color() -> str:
    """Генерує випадковий HEX-колір, який не використовується
    іншими сесіями на момент генерації.
    """
    used_color = []
    for session in sessions.copy().values():
        used_color.append(session["color"])
    color = "#" + secrets.token_hex(3)
    while color in used_color:
        color = "#" + secrets.token_hex(3)
    return color


def create_session(nickname):
    """Створює сесію користувача на 24 години.
    Повертає перенаправлення до чату з cookie session_id.
    """
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = {
        "nickname": nickname,
        "expires_at": time.time() + SESSION_LIFETIME,
        "color": generate_unique_color()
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


def get_valid_session(session_id):
    """Перевіряє існування та термін дії сесії.
    Повертає словник даних дійсної сесії або None.
    """
    session = sessions.get(session_id)
    if session is None:
        return None
    elif time.time() >= session["expires_at"]:
        sessions.pop(session_id, None)
        return None
    else:
        return session


def delete_session(session_id):
    """Видаляє сесію користувача за її ідентифікатором."""
    sessions.pop(session_id, None)
