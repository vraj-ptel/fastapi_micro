import jwt
from datetime import timedelta,datetime

secret='273a1c26a07d3abb6cd65d1891ae8677430417e7e17481220fab979bea799eaa'


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=24)
    to_encode['exp'] = expire
    jwt_token = jwt.encode(to_encode, secret, algorithm="HS256")
    return jwt_token
