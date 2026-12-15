import re
import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth import get_optional_user
from ..database import db_session
from ..session_manager import session_manager

router = APIRouter(prefix="/api/debug", tags=["debug"])

DANGEROUS_PATTERNS = [
    re.compile(r"rm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+/(\s|$|\*)"),
    re.compile(r"\bmkfs(\.[a-z0-9]+)?\b"),
    re.compile(r"\bdd\b.*\bof=/dev/"),
    re.compile(r":\(\)\s*\{\s*:\|:\s*&\s*\}\s*;"),
    re.compile(r"\bflash_erase\b"),
    re.compile(r">\s*/dev/mmcblk"),
]


class ExecRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    cmd: str
    timeout_sec: float = Field(default=10.0, ge=1.0, le=15.0)


def _record_cmd_log(
    user_id: int,
    device_label: str,
    cmd: str,
    exit_code: int,
    duration_ms: int,
    blocked: int,
    output_preview: str,
) -> int:
    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO command_logs (
                user_id, device_label, cmd, exit_code, duration_ms, blocked, output_preview, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                device_label,
                cmd[:512],
                exit_code,
                duration_ms,
                blocked,
                output_preview[:2000],
                int(time.time()),
            ),
        )
        return cur.lastrowid


@router.post("/exec")
async def exec_command(
    body: ExecRequest,
    user: Optional[dict] = Depends(get_optional_user),
):
    uid = user["id"] if user else 0
    raw_cmd = body.cmd.strip()

    # Boundary 1: Empty input
    if not raw_cmd:
        raise HTTPException(status_code=400, detail="命令不能为空")

    # Boundary 3a: Illegal / oversized input
    if "\x00" in body.cmd or len(raw_cmd) > 512:
        raise HTTPException(status_code=422, detail="命令长度不能超过 512 字符且不能包含空字节")

    client = session_manager.get(body.session_id)
    dev_label = str(client.device_info.get("model") or client.host)

    # Boundary 3b: Destructive command guardrail
    for pat in DANGEROUS_PATTERNS:
        if pat.search(raw_cmd):
            msg = "高危破坏性指令已被安全护栏拦截"
            _record_cmd_log(uid, dev_label, raw_cmd, 400, 1, 1, msg)
            raise HTTPException(status_code=400, detail=msg)

    try:
        res = await client.exec_cmd(raw_cmd, timeout=body.timeout_sec)
    except TimeoutError as exc:
        _record_cmd_log(uid, dev_label, raw_cmd, 504, int(body.timeout_sec * 1000), 0, "执行超时")
        raise HTTPException(status_code=504, detail=f"命令执行超时: {exc}") from exc
    except Exception as exc:
        _record_cmd_log(uid, dev_label, raw_cmd, 502, 0, 0, str(exc))
        raise HTTPException(status_code=502, detail=f"设备通信失败: {exc}") from exc

    log_id = _record_cmd_log(
        uid, dev_label, raw_cmd, res.exit_code, res.duration_ms, 0, res.output
    )
    return {
        "id": log_id,
        "device_label": dev_label,
        "cmd": raw_cmd,
        "exit_code": res.exit_code,
        "duration_ms": res.duration_ms,
        "output": res.output,
    }


@router.get("/history")
def list_history(limit: int = 30):
    safe_limit = max(1, min(limit, 100))
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT id, device_label, cmd, exit_code, duration_ms, blocked, output_preview, created_at
            FROM command_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (safe_limit,),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}
