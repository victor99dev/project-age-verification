import os
from functools import lru_cache

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import load_pem_private_key

ISSUER = "age-verification"
ALGORITHM = "RS256"
REQUIRED = ["iss", "aud", "iat", "exp", "jti", "verificationId", "ageThreshold", "status"]


@lru_cache
def chave():
    path = os.getenv("JWT_PRIVATE_KEY_FILE")
    if path:
        with open(path, "rb") as key_file:
            return load_pem_private_key(key_file.read(), password=None)
    if os.getenv("API_ENV", "development") not in {"development", "test"}:
        raise RuntimeError("JWT_PRIVATE_KEY_FILE is required outside development and test.")
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def emitir(claims):
    return jwt.encode(claims, chave(), algorithm=ALGORITHM)


def validar(token, audience):
    return jwt.decode(token, chave().public_key(), algorithms=[ALGORITHM], audience=audience,
                      issuer=ISSUER, options={"require": REQUIRED})

