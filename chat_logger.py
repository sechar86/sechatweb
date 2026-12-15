from pathlib import Path
from datetime import datetime

LOG_DIR = Path(__file__).resolve().parent / "logs"

def log_message(room_id: int, nickname: str, message: str):
    """Записує повідомлення в окремий лог-файл кімнати
    із зазначенням часу, нікнейму користувача та тексту повідомлення.
    Автоматично створює директорію для логів за її відсутності.
    """
    LOG_DIR.mkdir(exist_ok=True)
    log_file = LOG_DIR / f"room_{room_id}.log"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    nickname = nickname.replace("\n", "\\n").replace("\r","\\r")
    message = message.replace("\n", "\\n").replace("\r","\\r")
    log_entry = f"[{timestamp}] {nickname}: {message}\n"
    with open(log_file, "a", encoding="utf-8") as file:
        file.write(log_entry)