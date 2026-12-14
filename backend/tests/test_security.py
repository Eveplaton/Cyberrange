"""JWT 令牌安全回归测试。"""
import time

import jwt as pyjwt

from app.security import create_token, decode_token


def test_create_token_has_exp():
    token = create_token(1, 'test-key')
    payload = pyjwt.decode(token, 'test-key', algorithms=['HS256'])
    assert 'exp' in payload


def test_decode_token_rejects_expired():
    token = pyjwt.encode({'sub': '1', 'exp': int(time.time()) - 100}, 'test-key', algorithm='HS256')
    assert decode_token(token, 'test-key') is None
