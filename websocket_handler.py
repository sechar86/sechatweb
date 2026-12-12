from fastapi import WebSocket, WebSocketDisconnect
from sessions import get_valid_session

active_connections = []


async def broadcast(message: dict):
    for user in active_connections.copy():
        try:
            await user.send_json(message)
        except (WebSocketDisconnect, OSError, RuntimeError):
            if user in active_connections:
                active_connections.remove(user)


async def handle_websocket(websocket: WebSocket):
    """Перевіряє чи дійсна сесія.
        """
    session_id = websocket.cookies.get("session_id")
    session = get_valid_session(session_id)
    if session is None:
        await websocket.close(code=1008)
        return
    else:
        await websocket.accept()
        active_connections.append(websocket)
        nickname = session["nickname"]
        color = session["color"]
        try:
            await broadcast({
                "type": "system",
                "nickname": nickname,
                "message": "приєднався до чату"
            })
            while True:
                message = await websocket.receive_text()

                await broadcast({
                    "type": "message",
                    "nickname": nickname,
                    "message": message,
                    "color": color
                })

        except WebSocketDisconnect:
            print(f"{nickname} відключився")
        finally:
            if websocket in active_connections:
                active_connections.remove(websocket)
            await broadcast({
                "type": "system",
                "nickname": nickname,
                "message": "покинув чат"})
