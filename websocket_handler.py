from fastapi import WebSocket
from sessions import get_valid_session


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
        while True:
            message = await websocket.receive_text()
            await websocket.send_text(message)

