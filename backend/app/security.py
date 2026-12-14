import hashlib
import hmac
import secrets
import time

import jwt


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return f'{salt}:{digest}'


def verify_password(password: str, stored: str) -> bool:
    salt = stored.partition(':')[0]
    return hmac.compare_digest(hash_password(password, salt), stored)


def create_token(user_id: int, session_key: str) -> str:
    now = int(time.time())
    return jwt.encode({'sub': str(user_id), 'iat': now, 'exp': now + 28800}, session_key, algorithm='HS256')


def decode_token(token: str, session_key: str) -> int | None:
    try:
        payload = jwt.decode(token, session_key, algorithms=['HS256'])
        return int(payload['sub'])
    except Exception:
        return None
