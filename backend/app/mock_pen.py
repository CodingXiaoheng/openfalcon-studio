import hashlib
import io
import json
import os
import posixpath
import shlex
import time
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .config import settings
from .pen_transport import ExecResult, FileReadResult, ScreenshotResult


def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


class MockPenSandbox:
    """Offline Virtual Youdao Dictionary Pen P5 (960x266) sandbox for relay-free & offline testing."""

    def __init__(self, session_id: str, pin: str = "000000") -> None:
        if pin != "000000":
            raise PermissionError("虚拟沙箱配对 PIN 码固定为 000000")
        self.session_id = session_id
        self.host = "mock"
        self.port = 18492
        self.is_mock = True
        self.root = settings.mock_fs_dir.resolve()
        self.active_runtime = "openfalcon"
        self.active_app_id = "8080261207849201"
        self.active_app_name = "OpenFalcon Hub"
        self.active_page = "index"
        self.active_preview_lines = [
            "LAN Direct: 127.0.0.1:18492 (Virtual P5)",
            "Runtime: OpenFalcon v0.4.0 (API Level 3)",
            "Screen: 960x266 Pure-Black Strip Ready",
        ]
        self.device_info: dict[str, Any] = {
            "arch": "aarch64",
            "kernel": "4.19.111-youdao-p5",
            "libc_kind": "glibc",
            "libc_version": "2.29",
            "glibcxx_max": "GLIBCXX_3.4.25",
            "model": "Youdao Dictionary Pen P5 (Virtual Sandbox)",
            "sku": "YDP-P5-MOCK",
            "platform_id": "youdao_p5_stock",
            "has_wayland": True,
            "has_drm": False,
            "screen_hint": "960x266",
        }
        self._init_fs()

    def _init_fs(self) -> None:
        for rel in (
            "userdisk/openfalcon/current/bin",
            "userdisk/miniapp/8080261207849201",
            "userdisk/miniapp/org.openpen.demo",
            "userdisk/Documents",
            "etc/openfalcon",
            "tmp",
        ):
            (self.root / rel).mkdir(parents=True, exist_ok=True)

        pkg_json = self.root / "userdisk/miniapp/packages.json"
        if not pkg_json.exists():
            packages = [
                {
                    "appID": "8080261207849201",
                    "name": "OpenFalcon Hub",
                    "version": "0.2.9",
                    "entry": "index",
                },
                {
                    "appID": "org.openpen.demo",
                    "name": "纯黑词典示例",
                    "version": "1.0.0",
                    "entry": "index",
                },
            ]
            pkg_json.write_text(json.dumps(packages, ensure_ascii=False, indent=2), encoding="utf-8")

        prof = self.root / "etc/openfalcon/device_profile.json"
        if not prof.exists():
            prof.write_text(
                json.dumps(
                    {
                        "model": "Youdao Dictionary Pen P5",
                        "screenWidth": 960,
                        "screenHeight": 266,
                        "designHeight": 240,
                        "supportsLeftHandMode": True,
                        "renderer": "wayland-gles2",
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

        log_file = self.root / "tmp/openfalcon.log"
        if not log_file.exists():
            log_file.write_text(
                "[openfalcon] QuickJS 2025-09-13 engine initialized (heapLimit=64MB)\n"
                "[openfalcon] Wayland-EGL strip renderer ready (960x266, #000000)\n"
                "[of-agent] LAN direct listener active on 0.0.0.0:18492\n",
                encoding="utf-8",
            )

        readme = self.root / "userdisk/Documents/README.txt"
        if not readme.exists():
            readme.write_text(
                "Youdao P5 Virtual Sandbox Storage\n"
                "OpenFalcon Studio LAN Debug Target\n",
                encoding="utf-8",
            )

    def _resolve_virtual_path(self, vpath: str) -> Path:
        norm = posixpath.normpath("/" + (vpath or "/").lstrip("/"))
        rel = norm.lstrip("/")
        candidate = (self.root / rel).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise PermissionError("路径越界访问被拦截")
        return candidate

    def _load_packages(self) -> list[dict[str, Any]]:
        pkg_json = self.root / "userdisk/miniapp/packages.json"
        try:
            return json.loads(pkg_json.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save_packages(self, pkgs: list[dict[str, Any]]) -> None:
        pkg_json = self.root / "userdisk/miniapp/packages.json"
        pkg_json.write_text(json.dumps(pkgs, ensure_ascii=False, indent=2), encoding="utf-8")

    async def exec_cmd(self, cmd: str, timeout: float = 12.0) -> ExecResult:
        t0 = time.monotonic()
        raw = cmd.strip()
        if not raw:
            return ExecResult(exit_code=1, output="Empty command", duration_ms=1)

        if "uname" in raw:
            out = "Linux youdao-p5 4.19.111-rockchip #1 SMP PREEMPT aarch64 GNU/Linux\n"
            code = 0
        elif raw.startswith("free"):
            out = (
                "              total        used        free      shared  buff/cache   available\n"
                "Mem:            492         246         138          12         108         224\n"
                "Swap:             0           0           0\n"
            )
            code = 0
        elif raw.startswith("df"):
            out = (
                "Filesystem      Size  Used Avail Use% Mounted on\n"
                "/dev/root       512M  318M  194M  62% /\n"
                "/dev/mmcblk0p9   14G  3.8G  10.2G 27% /userdisk\n"
            )
            code = 0
        elif raw == "ps" or raw.startswith("ps "):
            out = (
                "  PID USER     COMMAND\n"
                "  412 root     /userdisk/openfalcon/bin/of-agent daemon\n"
                f"  588 root     /userdisk/openfalcon/current/bin/miniapp --app {self.active_app_id}\n"
                "  601 root     weston --backend=drm-backend.so\n"
            )
            code = 0
        elif "miniapp_cli" in raw:
            code, out = self._handle_miniapp_cli(raw)
        elif raw.startswith("ls"):
            code, out = self._handle_ls(raw)
        elif raw.startswith("cat "):
            code, out = self._handle_cat(raw)
        elif raw.startswith("echo "):
            out = raw[5:].strip().strip("'\"") + "\n"
            code = 0
        else:
            out = f"[mock-p5] executed: {raw}\n(OK)\n"
            code = 0

        dur = max(1, int((time.monotonic() - t0) * 1000))
        return ExecResult(exit_code=code, output=out, duration_ms=dur)

    def _handle_ls(self, raw: str) -> tuple[int, str]:
        try:
            tokens = shlex.split(raw)
        except ValueError as exc:
            return 2, f"ls: {exc}\n"
        path_arg = "/userdisk"
        for tok in tokens[1:]:
            if not tok.startswith("-"):
                path_arg = tok
                break
        try:
            target = self._resolve_virtual_path(path_arg)
            if not target.exists():
                return 1, f"ls: cannot access '{path_arg}': No such file or directory\n"
            if target.is_file():
                st = target.stat()
                return 0, f"-rw-r--r-- 1 root root {st.st_size} Dec 15 22:00 {target.name}\n"
            lines = ["total 0"]
            for ent in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name)):
                st = ent.stat()
                kind = "d" if ent.is_dir() else "-"
                perms = "rwxr-xr-x" if ent.is_dir() else "rw-r--r--"
                lines.append(f"{kind}{perms} 1 root root {st.st_size:8d} Dec 15 22:00 {ent.name}")
            return 0, "\n".join(lines) + "\n"
        except Exception as exc:
            return 1, f"ls: {exc}\n"

    def _handle_cat(self, raw: str) -> tuple[int, str]:
        try:
            tokens = shlex.split(raw)
            if len(tokens) < 2:
                return 1, "cat: missing file operand\n"
            target = self._resolve_virtual_path(tokens[1])
            return 0, target.read_text(encoding="utf-8", errors="replace")
        except Exception as exc:
            return 1, f"cat: {exc}\n"

    def _handle_miniapp_cli(self, raw: str) -> tuple[int, str]:
        pkgs = self._load_packages()
        if " install " in raw:
            # Extract path after install
            parts = raw.split(" install ", 1)[1].split("&&")[0].strip()
            amr_vpath = shlex.split(parts)[0]
            amr_local = self._resolve_virtual_path(amr_vpath)
            if not amr_local.exists():
                return 1, f"miniapp_cli: archive not found: {amr_vpath}\n"
            app_id = amr_local.stem.removeprefix("of_")
            app_name = app_id
            preview = [f"AppID: {app_id}", "Installed via OpenFalcon Studio"]
            try:
                with zipfile.ZipFile(amr_local, "r") as zf:
                    if "manifest.json" in zf.namelist():
                        mf = json.loads(zf.read("manifest.json").decode("utf-8"))
                        app_id = mf.get("appid") or app_id
                        app_name = mf.get("appName") or app_name
                        preview = [
                            f"{app_name} ({app_id})",
                            f"Version: {mf.get('version', '1.0.0')} | Design: 240spx",
                            "Status: Running on Virtual P5 Strip",
                        ]
            except Exception:
                pass
            pkgs = [p for p in pkgs if p.get("appID") != app_id]
            pkgs.insert(0, {"appID": app_id, "name": app_name, "version": "1.0.0", "entry": "index"})
            self._save_packages(pkgs)
            self.active_app_id = app_id
            self.active_app_name = app_name
            self.active_preview_lines = preview
            if " start " in raw:
                return 0, f"Installed {app_id} ({app_name}) and started page index\n"
            return 0, f"Installed {app_id} ({app_name})\n"

        if " list" in raw:
            return 0, json.dumps({"apps": pkgs}, ensure_ascii=False) + "\n"

        if " ping" in raw:
            return 0, json.dumps(
                {"ok": True, "activeApp": self.active_app_id, "runtime": self.active_runtime}
            ) + "\n"

        if " logs" in raw:
            log_file = self.root / "tmp/openfalcon.log"
            return 0, log_file.read_text(encoding="utf-8", errors="replace")

        if " start " in raw:
            after = raw.split(" start ", 1)[1].strip()
            toks = shlex.split(after)
            if toks:
                aid = toks[0]
                hit = next((p for p in pkgs if p.get("appID") == aid), None)
                self.active_app_id = aid
                self.active_app_name = hit["name"] if hit else aid
                self.active_preview_lines = [
                    f"{self.active_app_name}",
                    f"AppID: {aid}",
                    "Started via OpenFalcon Studio",
                ]
            return 0, f"Started {self.active_app_id}\n"

        if " stop" in raw:
            self.active_app_id = "8080261207849201"
            self.active_app_name = "OpenFalcon Hub"
            self.active_preview_lines = ["Returned to OpenFalcon Launcher"]
            return 0, "Stopped foreground MiniApp\n"

        if " uninstall " in raw:
            after = raw.split(" uninstall ", 1)[1].strip()
            toks = shlex.split(after)
            if toks:
                aid = toks[0]
                pkgs = [p for p in pkgs if p.get("appID") != aid]
                self._save_packages(pkgs)
                return 0, f"Uninstalled {aid}\n"
        return 0, json.dumps({"ok": True}) + "\n"

    async def read_file(self, path: str, timeout: float = 12.0) -> FileReadResult:
        target = self._resolve_virtual_path(path)
        if not target.is_file():
            raise FileNotFoundError(f"文件不存在: {path}")
        data = target.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        mode = target.stat().st_mode & 0o7777
        return FileReadResult(path=path, size=len(data), mode=mode, sha256=sha, data=data)

    async def write_file(
        self, path: str, data: bytes, mode: int = 0o644, timeout: float = 20.0
    ) -> str:
        target = self._resolve_virtual_path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return "ok"

    async def capture_screenshot(self, timeout: float = 10.0) -> ScreenshotResult:
        w, h = 960, 266
        img = Image.new("RGB", (w, h), (0, 0, 0))
        draw = ImageDraw.Draw(img)

        f_title = _load_font(28)
        f_body = _load_font(18)
        f_small = _load_font(15)

        # Pure-black Material 3 strip UI mockup matching active MiniApp
        draw.rounded_rectangle([18, 14, 942, 54], radius=14, fill=(18, 22, 28), outline=(52, 68, 86), width=1)
        draw.text((34, 24), f"OpenFalcon {self.active_runtime.upper()} · Youdao P5 (Virtual)", fill=(138, 226, 176), font=f_small)
        draw.text((735, 24), time.strftime("%H:%M:%S") + " · LAN", fill=(180, 195, 210), font=f_small)

        # Left primary card
        draw.rounded_rectangle([18, 68, 560, 248], radius=20, fill=(16, 20, 26), outline=(74, 144, 226), width=2)
        draw.text((38, 86), self.active_app_name[:28], fill=(255, 255, 255), font=f_title)
        draw.text((38, 128), f"AppID: {self.active_app_id}", fill=(130, 190, 255), font=f_body)
        y = 164
        for line in self.active_preview_lines[:3]:
            draw.text((38, y), str(line)[:48], fill=(205, 215, 225), font=f_small)
            y += 24

        # Right telemetry card
        draw.rounded_rectangle([578, 68, 942, 248], radius=20, fill=(14, 24, 18), outline=(66, 165, 115), width=1)
        draw.text((598, 88), "Strip Viewport 960x266", fill=(138, 226, 176), font=f_body)
        draw.text((598, 122), "Design Scale: 240spx", fill=(220, 230, 235), font=f_small)
        draw.text((598, 150), "Pure-Black OLED #000000", fill=(220, 230, 235), font=f_small)
        draw.text((598, 178), f"Page: /{self.active_page}", fill=(220, 230, 235), font=f_small)
        draw.text((598, 208), "LAN Sandbox Ready (000000)", fill=(138, 226, 176), font=f_small)

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return ScreenshotResult(png_bytes=buf.getvalue(), width=w, height=h, source="mock-p5-fb")

    async def agent_ipc(self, req: dict[str, Any], timeout: float = 8.0) -> dict[str, Any]:
        cmd = req.get("cmd")
        if cmd == "switch_to_openfalcon":
            self.active_runtime = "openfalcon"
            return {"ok": True, "data": {"switching": True, "active_runtime": "openfalcon"}}
        if cmd == "restore_stock":
            self.active_runtime = "stock"
            return {"ok": True, "data": {"restoring": True, "active_runtime": "stock"}}
        return {
            "ok": True,
            "data": {
                "agent_version": "0.2.9-mock",
                "active_runtime": self.active_runtime,
                "device": self.device_info,
                "lan": {"active": True, "port": 18492, "pin": "000000"},
            },
        }

    async def install_and_launch_amr(
        self, amr_bytes: bytes, app_id: str, page: str = "index"
    ) -> tuple[str, ScreenshotResult]:
        safe_id = "".join(c if c.isalnum() or c in "._-" else "_" for c in app_id)
        remote_tmp = f"/tmp/of_{safe_id}.amr"
        await self.write_file(remote_tmp, amr_bytes)
        res = await self.exec_cmd(
            f"miniapp_cli install {shlex.quote(remote_tmp)} && miniapp_cli start {shlex.quote(safe_id)} {shlex.quote(page)}"
        )
        self.active_page = page
        shot = await self.capture_screenshot()
        return res.output.strip(), shot

    async def close(self) -> None:
        return None
