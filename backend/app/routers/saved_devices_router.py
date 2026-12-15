import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import get_current_user, get_optional_user
from ..database import db_session

router = APIRouter(prefix="/api/saved-devices", tags=["saved-devices"])


class SavedDevicePayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    host: str = Field(..., min_length=1, max_length=128)
    port: int = Field(default=18492, ge=1, le=65535)
    pin_hint: str = Field(default="", max_length=16)
    model: str = Field(default="Youdao Dictionary Pen P5", max_length=64)


class SavedDeviceUpdatePayload(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=64)
    host: Optional[str] = Field(default=None, min_length=1, max_length=128)
    port: Optional[int] = Field(default=None, ge=1, le=65535)
    pin_hint: Optional[str] = Field(default=None, max_length=16)
    model: Optional[str] = Field(default=None, max_length=64)


@router.get("")
def list_saved_devices(user: Optional[dict] = Depends(get_optional_user)):
    uid = user["id"] if user else 0
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, name, host, port, pin_hint, model, last_connected_at, created_at
            FROM saved_devices
            WHERE user_id = ?
            ORDER BY last_connected_at DESC, id DESC
            """,
            (uid,),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("")
def create_saved_device(
    body: SavedDevicePayload,
    user: dict = Depends(get_current_user),
):
    name = body.name.strip()
    host = body.host.strip()
    if not name or not host:
        raise HTTPException(status_code=400, detail="设备名称和主机地址不能为空")
    now = int(time.time())
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO saved_devices (user_id, name, host, port, pin_hint, model, last_connected_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user["id"], name, host, body.port, body.pin_hint.strip(), body.model.strip(), 0, now),
        )
        row = conn.execute("SELECT * FROM saved_devices WHERE id = ?", (cur.lastrowid,)).fetchone()
    return {"item": dict(row)}


@router.put("/{device_id}")
def update_saved_device(
    device_id: int,
    body: SavedDeviceUpdatePayload,
    user: dict = Depends(get_current_user),
):
    with db_session() as conn:
        existing = conn.execute(
            "SELECT * FROM saved_devices WHERE id = ? AND user_id = ?",
            (device_id, user["id"]),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="设备记录不存在")

        name = body.name.strip() if body.name is not None else existing["name"]
        host = body.host.strip() if body.host is not None else existing["host"]
        port = body.port if body.port is not None else existing["port"]
        pin_hint = body.pin_hint.strip() if body.pin_hint is not None else existing["pin_hint"]
        model = body.model.strip() if body.model is not None else existing["model"]

        if not name or not host:
            raise HTTPException(status_code=400, detail="设备名称和主机地址不能为空")

        conn.execute(
            """
            UPDATE saved_devices
            SET name = ?, host = ?, port = ?, pin_hint = ?, model = ?
            WHERE id = ? AND user_id = ?
            """,
            (name, host, port, pin_hint, model, device_id, user["id"]),
        )
        updated = conn.execute("SELECT * FROM saved_devices WHERE id = ?", (device_id,)).fetchone()
    return {"item": dict(updated)}


@router.delete("/{device_id}")
def delete_saved_device(
    device_id: int,
    user: dict = Depends(get_current_user),
):
    with db_session() as conn:
        cur = conn.execute(
            "DELETE FROM saved_devices WHERE id = ? AND user_id = ?",
            (device_id, user["id"]),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="设备记录不存在")
    return {"ok": True, "deleted_id": device_id}
