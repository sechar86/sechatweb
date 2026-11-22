from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse
import sqlite3
app = FastAPI()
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
    return {"user_exists": users_exists}