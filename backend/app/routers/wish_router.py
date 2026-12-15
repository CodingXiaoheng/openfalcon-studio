import asyncio
import base64
import time
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ..auth import get_optional_user
from ..database import db_session
from ..session_manager import session_manager
from ..wish_agent import compile_vue_source, run_wish_pipeline

router = APIRouter(prefix="/api/wishes", tags=["wishes"])


class CreateWishRequest(BaseModel):
    prompt: str
    target_profile: Literal["p5", "x3s", "r3", "x5", "x7pro"] = "p5"


class DeployWishRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    page: str = Field(default="index", max_length=64)


def _row_to_summary(row) -> dict:
    d = dict(row)
    return {
        "id": d["id"],
        "title": d["title"],
        "prompt": d["prompt"],
        "target_profile": d["target_profile"],
        "app_id": d["app_id"],
        "status": d["status"],
        "stage_text": d["stage_text"],
        "heal_rounds": d["heal_rounds"],
        "compile_ok": bool(d["compile_ok"]),
        "amr_size": d["amr_size"],
        "has_shot": bool(d["last_shot_b64"]),
        "error_msg": d["error_msg"],
        "created_at": d["created_at"],
        "updated_at": d["updated_at"],
    }


@router.post("")
async def create_wish(
    body: CreateWishRequest,
    background_tasks: BackgroundTasks,
    wait: bool = Query(default=False),
    user: Optional[dict] = Depends(get_optional_user),
):
    prompt = body.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=400, detail="许愿描述不能为空")
    if len(prompt) > 1000:
        raise HTTPException(status_code=422, detail="许愿描述请控制在 1000 字以内")

    uid = user["id"] if user else 0
    now = int(time.time())
    short_title = prompt[:16] + ("..." if len(prompt) > 16 else "")

    with db_session() as conn:
        cur = conn.execute(
            """
            INSERT INTO wish_tasks (
                user_id, title, prompt, target_profile, app_id, status, stage_text,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                short_title,
                prompt,
                body.target_profile,
                "org.openpen.wish.pending",
                "pending",
                "已提交许愿队列",
                now,
                now,
            ),
        )
        task_id = cur.lastrowid
        app_id = f"org.openpen.wish.w{task_id}"
        conn.execute("UPDATE wish_tasks SET app_id = ? WHERE id = ?", (app_id, task_id))

    if wait:
        await run_wish_pipeline(task_id)
    else:
        background_tasks.add_task(run_wish_pipeline, task_id)

    with db_session() as conn:
        row = conn.execute("SELECT * FROM wish_tasks WHERE id = ?", (task_id,)).fetchone()
    if wait:
        d = dict(row)
        d["compile_ok"] = bool(d["compile_ok"])
        return {"item": d}
    return {"item": _row_to_summary(row)}


@router.get("")
def list_wishes(limit: int = 30):
    safe_limit = max(1, min(limit, 100))
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM wish_tasks ORDER BY id DESC LIMIT ?",
            (safe_limit,),
        ).fetchall()
    return {"items": [_row_to_summary(r) for r in rows]}


@router.get("/{wish_id}")
def get_wish_detail(wish_id: int):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM wish_tasks WHERE id = ?", (wish_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="许愿作品不存在")
    d = dict(row)
    d["compile_ok"] = bool(d["compile_ok"])
    return {"item": d}


@router.get("/{wish_id}/download")
def download_wish_amr(wish_id: int):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM wish_tasks WHERE id = ?", (wish_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="许愿作品不存在")
    amr_path = Path(row["amr_path"]) if row["amr_path"] else None
    if not amr_path or not amr_path.is_file():
        raise HTTPException(status_code=404, detail="该作品尚未编译出 .amr 文件")
    return FileResponse(
        path=str(amr_path),
        media_type="application/octet-stream",
        filename=f"{row['app_id']}.amr",
    )


@router.post("/{wish_id}/deploy")
async def deploy_wish_to_pen(wish_id: int, body: DeployWishRequest):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM wish_tasks WHERE id = ?", (wish_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="许愿作品不存在")

    amr_path = Path(row["amr_path"]) if row["amr_path"] else None
    if not amr_path or not amr_path.is_file():
        if row["vue_source"]:
            ok, report, compiled_path = await compile_vue_source(
                wish_id, row["app_id"], row["title"], row["vue_source"]
            )
            if not ok or compiled_path is None:
                raise HTTPException(status_code=400, detail=f"编译 .amr 失败: {report}")
            amr_path = compiled_path
            with db_session() as conn:
                conn.execute(
                    "UPDATE wish_tasks SET amr_path = ?, amr_size = ?, verify_report = ?, compile_ok = 1 WHERE id = ?",
                    (str(amr_path), amr_path.stat().st_size, report, wish_id),
                )
        else:
            raise HTTPException(status_code=400, detail="该作品尚未完成编译，无法推送")

    client = session_manager.get(body.session_id)
    amr_bytes = amr_path.read_bytes()
    try:
        install_output, shot = await client.install_and_launch_amr(
            amr_bytes, row["app_id"], page=body.page
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"推送安装到词典笔失败: {exc}") from exc

    shot_b64 = base64.b64encode(shot.png_bytes).decode("ascii")
    with db_session() as conn:
        conn.execute(
            "UPDATE wish_tasks SET last_shot_b64 = ?, updated_at = ? WHERE id = ?",
            (shot_b64, int(time.time()), wish_id),
        )

    return {
        "ok": True,
        "app_id": row["app_id"],
        "install_output": install_output,
        "screenshot_b64": shot_b64,
        "width": shot.width,
        "height": shot.height,
    }
