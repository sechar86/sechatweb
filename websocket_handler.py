from fastapi import WebSocket, WebSocketDisconnect
from sessions import get_valid_session
from database import get_room_for_user
from chat_logger import log_message
active_connections = {}


async def broadcast(room_id: int, message: dict):
    """Надсилає повідомлення всім підключеним учасникам кімнати.
    Видаляє зі списку з'єднання, для яких надсилання завершилося помилкою.
    """
    connections = active_connections.get(room_id, [])

    for user in connections.copy():
        try:
            await user.send_json(message)
        except (WebSocketDisconnect, OSError, RuntimeError):
            if user in connections:
                connections.remove(user)


async def handle_websocket(websocket: WebSocket, room_id: int = 0):
    """Керує WebSocket-з'єднанням користувача.
Перевіряє сесію та доступ до кімнати під час підключення,
обробляє повідомлення, логування та сповіщення про вхід і вихід.
"""
    session_id = websocket.cookies.get("session_id")
    session = get_valid_session(session_id)
    if session is None:
        await websocket.close(code=1008)
        return
    else:
        if room_id != 0:
            room = get_room_for_user(room_id, session["nickname"])

            if room is None:
                await websocket.close(code=1008)
                return
        await websocket.accept()
        connections = active_connections.setdefault(room_id, [])
        connections.append(websocket)
        nickname = session["nickname"]
        color = session["color"]
        try:
            await broadcast(room_id, {
                "type": "system",
                "nickname": nickname,
                "message": "приєднався до чату"
            })
            while True:
                message = await websocket.receive_text()
                log_message(room_id, nickname, message)
                await broadcast(room_id, {
                    "type": "message",
                    "nickname": nickname,
                    "message": message,
                    "color": color
                })

        except WebSocketDisconnect:
            print(f"{nickname} відключився")
        finally:
            if websocket in connections:
                connections.remove(websocket)
            await broadcast(room_id, {
                "type": "system",
                "nickname": nickname,
                "message": "покинув чат"})
