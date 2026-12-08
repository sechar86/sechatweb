from pwdlib import PasswordHash
from database import get_password_hash, create_user

password_hash = PasswordHash.recommended()


def authenticate_user(nickname: str, password: str) -> bool:
    """Перевіряє нікнейм і пароль користувача.
    Повертає True при успішній автентифікації, інакше False.
    """
    stored_hash = get_password_hash(nickname)
    return stored_hash is not None and password_hash.verify(password, stored_hash)


def register_user(nickname: str, password: str) -> bool:
    """Хешує пароль та створює нового користувача в БД.
    Повертає True при успішній реєстрації, інакше False.
    """
    hashed_password = password_hash.hash(password)
    user_created = create_user(nickname, hashed_password)
    return user_created