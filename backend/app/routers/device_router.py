import asyncio
import base64
import time
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from ..auth import get_optional_user
from ..config import settings
from ..database import db_session
from ..lan_client import discover_lan_pens_sync
from ..session_manager import session_manager

router = APIRouter(prefix="/api/devices", tags=["devices"])


class DiscoverRequest(BaseModel):
    port: int = Field(default=settings.lan_default_port, ge=1, le=65535)


class ConnectRequest(BaseModel):
    host: str = Field(..., min_length=1, max_length=128)
    port: int = Field(default=settings.lan_default_port, ge=1, le=65535)
    pin: str = Field(..., min_length=1, max_length=16)


class SessionActionRequest(BaseModel):
    session_id: str = Field(..., min_length=1)


class RuntimeSwitchRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    target: Literal["openfalcon", "stock"]


@router.post("/discover")
async def discover_devices(body: Optional[DiscoverRequest] = None):
    port = body.port if body else settings.lan_default_port
    real_pens = await asyncio.to_thread(discover_lan_pens_sync, port, 0.85)
    virtual_pen = {
        "host": "mock",
        "port": port,
        "model": "Youdao Dictionary Pen P5 (Virtual Sandbox)",
        "sku": "YDP-P5-MOCK",
        "arch": "aarch64",
        "platform_id": "youdao_p5_stock",
        "lan_ips": ["127.0.0.1"],
        "pin_required": True,
        "pin_hint": "000000",
        "is_mock": True,
    }
    return {"devices": [*real_pens, virtual_pen]}


@router.post("/connect")
async def connect_device(
    body: ConnectRequest,
    user: Optional[dict] = Depends(get_optional_user),
):
    client = await session_manager.connect(body.host, body.port, body.pin)
    if user:
        with db_session() as conn:
            conn.execute(
                """
                UPDATE saved_devices
                SET last_connected_at = ?
                WHERE user_id = ? AND host = ? AND port = ?
                """,
                (int(time.time()), user["id"], body.host.strip(), body.port),
            )

    agent_status = {}
    try:
        ipc_res = await client.agent_ipc({"cmd": "status"})
        if ipc_res.get("ok"):
            agent_status = ipc_res.get("data") or {}
    except Exception:
        pass

    shot_b64 = ""
    shot_w = 0
    shot_h = 0
    try:
        shot = await client.capture_screenshot()
        shot_b64 = base64.b64encode(shot.png_bytes).decode("ascii")
        shot_w = shot.width
        shot_h = shot.height
    except Exception:
        pass

    return {
        "session_id": client.session_id,
        "host": client.host,
        "port": client.port,
        "is_mock": client.is_mock,
        "device": client.device_info,
        "agent_status": agent_status,
        "screenshot_b64": shot_b64,
        "screenshot_width": shot_w,
        "screenshot_height": shot_h,
    }


@router.get("/session/{session_id}")
async def get_session_status(session_id: str):
    client = session_manager.get(session_id)
    agent_status = {}
    try:
        ipc_res = await client.agent_ipc({"cmd": "status"})
        if ipc_res.get("ok"):
            agent_status = ipc_res.get("data") or {}
    except Exception:
        pass
    return {
        "session_id": client.session_id,
        "host": client.host,
        "port": client.port,
        "is_mock": client.is_mock,
        "device": client.device_info,
        "agent_status": agent_status,
    }


@router.post("/screenshot")
async def take_screenshot(body: SessionActionRequest):
    client = session_manager.get(body.session_id)
    shot = await client.capture_screenshot()
    return {
        "ok": True,
        "width": shot.width,
        "height": shot.height,
        "source": shot.source,
        "screenshot_b64": base64.b64encode(shot.png_bytes).decode("ascii"),
    }


@router.post("/runtime-switch")
async def switch_runtime(body: RuntimeSwitchRequest):
    client = session_manager.get(body.session_id)
    cmd = "switch_to_openfalcon" if body.target == "openfalcon" else "restore_stock"
    res = await client.agent_ipc({"cmd": cmd})
    return {"ok": bool(res.get("ok", True)), "result": res}


@router.delete("/session/{session_id}")
async def disconnect_session(session_id: str):
    closed = await session_manager.close(session_id)
    return {"ok": True, "closed": closed}
