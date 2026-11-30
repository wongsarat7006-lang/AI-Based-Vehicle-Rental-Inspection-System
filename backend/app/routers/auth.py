from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models as m
from ..db import get_db
from ..security import create_token, current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


def _me(u: m.User) -> dict:
    return {"user_id": u.user_id, "name": u.name, "email": u.email, "role": u.role,
            "staff_id": u.staff.staff_id if u.staff else None}


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(m.User).where(m.User.email == body.email.strip().lower()))
    if not u or not u.is_active or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "อีเมลหรือรหัสผ่านไม่ถูกต้อง")
    return {"access_token": create_token(u), "token_type": "bearer", "user": _me(u)}


@router.get("/me")
def me(u: m.User = Depends(current_user)):
    return _me(u)
