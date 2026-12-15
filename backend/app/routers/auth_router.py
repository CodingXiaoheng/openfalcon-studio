import re
import time
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..database import db_session

router = APIRouter(prefix="/api/auth", tags=["auth"])


class AuthRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=32)
    password: str = Field(..., min_length=1, max_length=128)


def _validate_credentials(username: str, password: str) -> tuple[str, str]:
    uname = username.strip()
    if not uname:
        raise HTTPException(status_code=400, detail="用户名不能为空")
    if len(uname) < 3 or len(uname) > 32 or not re.match(r"^[a-zA-Z0-9_.-]+$", uname):
        raise HTTPException(
            status_code=422,
            detail="用户名需为 3~32 位字母、数字或 _.- 字符",
        )
    if len(password) < 6:
        raise HTTPException(status_code=422, detail="密码长度不能少于 6 位")
    return uname, password


@router.post("/register")
def register(body: AuthRequest):
    uname, pwd = _validate_credentials(body.username, body.password)
    pw_hash = hash_password(pwd)
    now = int(time.time())
    with db_session() as conn:
        exists = conn.execute("SELECT id FROM users WHERE username = ?", (uname,)).fetchone()
        if exists:
            raise HTTPException(status_code=409, detail="该用户名已被注册")
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (uname, pw_hash, now),
        )
        user_id = cur.lastrowid
        # Seed a default virtual sandbox bookmark for the new user
        conn.execute(
            """
            INSERT INTO saved_devices (user_id, name, host, port, pin_hint, model, last_connected_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, "虚拟 P5 调试沙箱", "mock", 18492, "000000", "Youdao Dictionary Pen P5 (Virtual)", now, now),
        )
    token = create_access_token(user_id, uname)
    return {
        "token": token,
        "user": {"id": user_id, "username": uname, "created_at": now},
    }


@router.post("/login")
def login(body: AuthRequest):
    uname = body.username.strip()
    if not uname or not body.password:
        raise HTTPException(status_code=400, detail="用户名和密码不能为空")
    with db_session() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, created_at FROM users WHERE username = ?",
            (uname,),
        ).fetchone()
    if row is None or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    token = create_access_token(row["id"], row["username"])
    return {
        "token": token,
        "user": {
            "id": row["id"],
            "username": row["username"],
            "created_at": row["created_at"],
        },
    }


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {"user": user}
