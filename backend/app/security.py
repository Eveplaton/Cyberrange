import hashlib
import hmac
import secrets
import time

import jwt


def hash_password(password: str, salt: str | None = None) -> str:  # 随机盐 16 字节 + scrypt 算哈希，返回「盐:摘要」
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return f'{salt}:{digest}'


def verify_password(password: str, stored: str) -> bool:  # 取出旧盐重算哈希并做常量时间比较
    salt = stored.partition(':')[0]
    return hmac.compare_digest(hash_password(password, salt), stored)


def create_token(user_id: int, session_key: str) -> str:  # 签发 JWT（sub=用户编号，8 小时过期，HS256）
    now = int(time.time())
    return jwt.encode({'sub': str(user_id), 'iat': now, 'exp': now + 28800}, session_key, algorithm='HS256')


def decode_token(token: str, session_key: str) -> int | None:  # 校验 JWT 签名和过期时间，返回 user_id；无效返回 None
    try:
        payload = jwt.decode(token, session_key, algorithms=['HS256'])
        return int(payload['sub'])
    except Exception:
        return None
