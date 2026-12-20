import hashlib
from datetime import timedelta, timezone
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .config import cfg
from .db import add, session
from .models import Profile, User, now

router = APIRouter(prefix="/auth", tags=["Account"])
DB = Annotated[Session, Depends(session)]
hasher = PasswordHasher()
dummy = hasher.hash("unused")


class Credentials(BaseModel):
    email: EmailStr
    password: SecretStr = Field(min_length=10, max_length=128)


class Confirm(BaseModel):
    password: SecretStr = Field(max_length=128)


def binding(user):
    return hashlib.sha256(user.password_hash.encode()).hexdigest()


def verify(user, password):
    try:
        return (
            hasher.verify(
                user.password_hash if user else dummy, password.get_secret_value()
            )
            and user is not None
        )
    except VerificationError:
        return False


@router.post("/register", status_code=201)
def register(body: Credentials, db: DB):
    pw = body.password.get_secret_value()
    if not any(c.isalpha() for c in pw) or not any(
        not c.isspace() and not c.isalpha() for c in pw
    ):
        raise HTTPException(422, "Combine letters and numbers or symbols")
    user = add(db, User, email=body.email.lower(), password_hash=hasher.hash(pw))
    add(db, Profile, user_id=user.id)
    db.commit()
    return {"registered": True}


@router.post("/login")
def login(body: Credentials, db: DB):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not verify(user, body.password):
        raise HTTPException(401, "Invalid email or password")
    exp = now().replace(tzinfo=timezone.utc) + timedelta(
        minutes=cfg.access_token_expire_minutes
    )
    token = jwt.encode(
        dict(sub=str(user.id), ver=user.version, exp=exp, account=binding(user)),
        cfg.jwt_secret_key.get_secret_value(),
        algorithm=cfg.jwt_algorithm,
    )
    return {"access_token": token, "token_type": "bearer", "expires": exp}


def current(
    db: DB, credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]
):
    try:
        claims = jwt.decode(
            credentials.credentials,
            cfg.jwt_secret_key.get_secret_value(),
            algorithms=[cfg.jwt_algorithm],
            options={"require": ["sub", "exp", "ver"]},
        )
        user = db.get(User, int(claims["sub"]))
        if (
            user
            and claims["ver"] == user.version
            and claims.get("account") == binding(user)
        ):
            return user.id
    except (jwt.InvalidTokenError, ValueError):
        pass
    raise HTTPException(401, "Please sign in again")


UID = Annotated[int, Depends(current)]


@router.post("/logout")
def logout(db: DB, uid: UID):
    db.execute(update(User).where(User.id == uid).values(version=User.version + 1))
    db.commit()
    return {"signed_out": True}
