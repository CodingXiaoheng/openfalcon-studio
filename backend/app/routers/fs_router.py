import json
import posixpath
import shlex
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ..session_manager import session_manager

router = APIRouter(prefix="/api/fs", tags=["fs"])


class WriteFileRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    path: str = Field(..., min_length=1, max_length=512)
    content: str = Field(..., max_length=262144)


class AppActionRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    app_id: str = Field(..., min_length=1, max_length=64)
    action: Literal["start", "stop", "uninstall"]


def _parse_ls_output(raw: str) -> list[dict]:
    entries: list[dict] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("total "):
            continue
        parts = line.split(maxsplit=8)
        if len(parts) < 9:
            continue
        perms, _links, _owner, _group, size_str, m1, m2, m3, name = parts
        if name in (".", ".."):
            continue
        is_dir = perms.startswith("d")
        is_link = perms.startswith("l")
        if is_link and " -> " in name:
            name = name.split(" -> ", 1)[0]
        try:
            size = int(size_str)
        except ValueError:
            size = 0
        entries.append(
            {
                "name": name,
                "is_dir": is_dir,
                "is_link": is_link,
                "perms": perms,
                "size": size,
                "mtime": f"{m1} {m2} {m3}",
            }
        )
    entries.sort(key=lambda e: (not e["is_dir"], e["name"].lower()))
    return entries


@router.get("/list")
async def list_dir(session_id: str, path: str = "/userdisk"):
    client = session_manager.get(session_id)
    norm_path = posixpath.normpath("/" + (path or "/").lstrip("/"))
    res = await client.exec_cmd(f"ls -la {shlex.quote(norm_path)}", timeout=8.0)
    if res.exit_code != 0:
        raise HTTPException(status_code=404, detail=res.output.strip() or f"无法读取目录 {norm_path}")
    return {"path": norm_path, "entries": _parse_ls_output(res.output)}


@router.get("/read")
async def read_file(session_id: str, path: str):
    client = session_manager.get(session_id)
    norm_path = posixpath.normpath("/" + (path or "/").lstrip("/"))
    try:
        fres = await client.read_file(norm_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取文件失败: {exc}") from exc

    if fres.size > 256 * 1024:
        raise HTTPException(status_code=413, detail="文件超过 256 KB 在线预览上限")

    is_binary = b"\x00" in fres.data[:4096]
    text = "" if is_binary else fres.data.decode("utf-8", errors="replace")
    return {
        "path": norm_path,
        "size": fres.size,
        "mode": oct(fres.mode),
        "sha256": fres.sha256,
        "is_binary": is_binary,
        "content": text,
    }


@router.post("/write")
async def write_file(body: WriteFileRequest):
    client = session_manager.get(body.session_id)
    norm_path = posixpath.normpath("/" + body.path.lstrip("/"))
    try:
        msg = await client.write_file(norm_path, body.content.encode("utf-8"), mode=0o644)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"写入文件失败: {exc}") from exc
    return {"ok": True, "path": norm_path, "message": msg}


MINIAPP_CLI_PREFIX = (
    "CLI=/userdisk/openfalcon/current/bin/miniapp_cli; "
    '[ -x "$CLI" ] || CLI=$(ls -1 /userdisk/openfalcon/slots/*/bin/miniapp_cli 2>/dev/null | tail -n 1); '
    '[ -n "$CLI" ] && [ -x "$CLI" ] || CLI=miniapp_cli; '
)


def _normalize_app_entry(item: dict) -> dict | None:
    app_id = str(item.get("appID") or item.get("appid") or item.get("id") or "").strip()
    if not app_id:
        return None
    name = str(item.get("name") or item.get("appName") or item.get("title") or app_id).strip()
    version = str(item.get("version") or item.get("ver") or "1.0").strip() or "1.0"
    return {
        "appID": app_id,
        "name": name,
        "version": version,
        "showOnDesktop": bool(item.get("showOnDesktop", True)),
    }


def _parse_installed_apps_output(raw: str) -> list[dict]:
    text = (raw or "").strip()
    if not text:
        return []

    parsed = None
    try:
        parsed = json.loads(text)
    except Exception:
        for line in reversed(text.splitlines()):
            line = line.strip()
            if line.startswith("{") or line.startswith("["):
                try:
                    parsed = json.loads(line)
                    break
                except Exception:
                    continue

    apps: list[dict] = []
    seen: set[str] = set()
    if parsed is not None:
        raw_items = None
        if isinstance(parsed, dict):
            for key in ("packages", "apps", "items"):
                if isinstance(parsed.get(key), list):
                    raw_items = parsed[key]
                    break
        elif isinstance(parsed, list):
            raw_items = parsed

        if isinstance(raw_items, list):
            for item in raw_items:
                if isinstance(item, dict):
                    norm = _normalize_app_entry(item)
                    if norm and norm["appID"] not in seen:
                        seen.add(norm["appID"])
                        apps.append(norm)
            return apps

    # Fallback: parse line-based miniapp_cli list output
    for line in text.splitlines():
        parts = line.strip().split(maxsplit=1)
        if parts and not parts[0].startswith(("[", "{")):
            app_id = parts[0]
            if app_id not in seen:
                seen.add(app_id)
                apps.append(
                    {
                        "appID": app_id,
                        "name": parts[1] if len(parts) > 1 else app_id,
                        "version": "1.0",
                        "showOnDesktop": True,
                    }
                )
    return apps


@router.get("/apps")
async def list_installed_apps(session_id: str):
    client = session_manager.get(session_id)
    res = await client.exec_cmd(
        MINIAPP_CLI_PREFIX
        + '"$CLI" list 2>/dev/null '
        + '|| cat /userdisk/miniapp/data/mini_app/pkg/packages.json 2>/dev/null '
        + '|| cat /userdisk/openfalcon/pkg/packages.json 2>/dev/null '
        + '|| cat /userdisk/miniapp/packages.json 2>/dev/null '
        + '|| echo "[]"',
        timeout=8.0,
    )
    apps = _parse_installed_apps_output(res.output)

    ping_res = await client.exec_cmd(
        MINIAPP_CLI_PREFIX + '"$CLI" ping 2>/dev/null || true',
        timeout=5.0,
    )
    active_app = ""
    try:
        active_app = json.loads(ping_res.output.strip()).get("activeApp", "")
    except Exception:
        pass

    active_app_name = ""
    if active_app:
        for app_entry in apps:
            if app_entry["appID"] == active_app:
                active_app_name = app_entry["name"]
                break

    return {"apps": apps, "active_app": active_app, "active_app_name": active_app_name}


@router.post("/apps/action")
async def control_app(body: AppActionRequest):
    client = session_manager.get(body.session_id)
    safe_id = "".join(c if c.isalnum() or c in "._-" else "_" for c in body.app_id)
    cmd = MINIAPP_CLI_PREFIX + f'"$CLI" {body.action} {shlex.quote(safe_id)}'
    res = await client.exec_cmd(cmd, timeout=10.0)
    if res.exit_code != 0:
        raise HTTPException(status_code=500, detail=res.output.strip() or f"操作 {body.action} 失败")
    return {"ok": True, "output": res.output.strip(), "app_id": safe_id, "action": body.action}
