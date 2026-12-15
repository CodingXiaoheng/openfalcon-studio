from typing import Optional

from fastapi import APIRouter

from ..database import db_session
from ..session_manager import session_manager

router = APIRouter(prefix="/api/stats", tags=["stats"])


def _parse_free_mb(raw: str) -> dict:
    for line in raw.splitlines():
        if line.lower().startswith("mem:"):
            parts = line.split()
            if len(parts) >= 4:
                try:
                    total = int(parts[1])
                    used = int(parts[2])
                    free = int(parts[3])
                    pct = round(used * 100 / total, 1) if total > 0 else 0.0
                    return {"total_mb": total, "used_mb": used, "free_mb": free, "used_pct": pct}
                except ValueError:
                    pass
    return {"total_mb": 0, "used_mb": 0, "free_mb": 0, "used_pct": 0.0}


def _parse_df_userdisk(raw: str) -> dict:
    fallback = {"mount": "/userdisk", "total_mb": 0, "used_mb": 0, "avail_mb": 0, "used_pct": 0.0}
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.startswith("Filesystem")]
    chosen = None
    for ln in lines:
        if "/userdisk" in ln:
            chosen = ln
            break
    if chosen is None and lines:
        chosen = lines[-1]
    if not chosen:
        return fallback

    parts = chosen.split()
    if len(parts) >= 6:
        try:
            total_k = int(parts[1])
            used_k = int(parts[2])
            avail_k = int(parts[3])
            pct = round(used_k * 100 / total_k, 1) if total_k > 0 else 0.0
            return {
                "mount": parts[5],
                "total_mb": round(total_k / 1024, 1),
                "used_mb": round(used_k / 1024, 1),
                "avail_mb": round(avail_k / 1024, 1),
                "used_pct": pct,
            }
        except ValueError:
            pass
    return fallback


@router.get("/overview")
async def get_stats_overview(session_id: Optional[str] = None):
    with db_session() as conn:
        cmd_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_commands,
                SUM(CASE WHEN blocked = 1 THEN 1 ELSE 0 END) AS blocked_commands,
                ROUND(AVG(duration_ms), 1) AS avg_duration_ms
            FROM command_logs
            """
        ).fetchone()

        top_cmd_rows = conn.execute(
            """
            SELECT cmd, COUNT(*) AS cnt, MAX(blocked) AS blocked
            FROM command_logs
            GROUP BY cmd
            ORDER BY cnt DESC, id DESC
            LIMIT 5
            """
        ).fetchall()

        wish_row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_wishes,
                SUM(CASE WHEN compile_ok = 1 THEN 1 ELSE 0 END) AS succeeded_wishes,
                SUM(CASE WHEN heal_rounds > 0 AND compile_ok = 1 THEN 1 ELSE 0 END) AS self_healed_wishes,
                SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_wishes
            FROM wish_tasks
            """
        ).fetchone()

        profile_rows = conn.execute(
            """
            SELECT target_profile, COUNT(*) AS cnt
            FROM wish_tasks
            GROUP BY target_profile
            ORDER BY cnt DESC
            """
        ).fetchall()

        saved_count = conn.execute("SELECT COUNT(*) FROM saved_devices").fetchone()[0]

    total_wishes = int(wish_row["total_wishes"] or 0)
    succeeded_wishes = int(wish_row["succeeded_wishes"] or 0)
    compile_rate = round((succeeded_wishes * 100.0) / total_wishes, 1) if total_wishes > 0 else 100.0

    pen_telemetry = None
    if session_id:
        try:
            client = session_manager.get(session_id)
            mem_res = await client.exec_cmd("free -m", timeout=5.0)
            df_res = await client.exec_cmd("df -k /userdisk 2>/dev/null || df -k /", timeout=5.0)
            pen_telemetry = {
                "connected": True,
                "model": client.device_info.get("model") or client.host,
                "is_mock": client.is_mock,
                "memory": _parse_free_mb(mem_res.output),
                "storage": _parse_df_userdisk(df_res.output),
            }
        except Exception:
            pen_telemetry = None

    return {
        "commands": {
            "total": int(cmd_row["total_commands"] or 0),
            "blocked": int(cmd_row["blocked_commands"] or 0),
            "avg_duration_ms": float(cmd_row["avg_duration_ms"] or 0.0),
            "top": [dict(r) for r in top_cmd_rows],
        },
        "wishes": {
            "total": total_wishes,
            "succeeded": succeeded_wishes,
            "failed": int(wish_row["failed_wishes"] or 0),
            "self_healed": int(wish_row["self_healed_wishes"] or 0),
            "compile_success_rate": compile_rate,
            "by_profile": [dict(r) for r in profile_rows],
        },
        "saved_devices_count": int(saved_count),
        "pen_telemetry": pen_telemetry,
    }
