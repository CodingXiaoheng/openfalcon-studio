import asyncio
import io
import json
import shlex
import socket
import struct
import time
from typing import Any, Optional
from urllib.parse import quote

try:
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None  # type: ignore[assignment]

import websockets
from PIL import Image

from .config import settings
from .pen_transport import ExecResult, FileReadResult, ScreenshotResult

TUNNEL_HEADER_FMT = ">BII"
TUNNEL_HEADER_LEN = 9

FRAME_CONTROL = 1
FRAME_DATA = 2
FRAME_EOF = 3
FRAME_ERROR = 4
FRAME_PEER_GONE = 5
FRAME_PING = 6


def encode_frame(kind: int, conn_id: int, stream_id: int, payload: bytes = b"") -> bytes:
    return struct.pack(TUNNEL_HEADER_FMT, kind, conn_id, stream_id) + payload


def decode_frame(raw: bytes) -> Optional[tuple[int, int, int, bytes]]:
    if len(raw) < TUNNEL_HEADER_LEN:
        return None
    kind, conn_id, stream_id = struct.unpack(TUNNEL_HEADER_FMT, raw[:TUNNEL_HEADER_LEN])
    return kind, conn_id, stream_id, raw[TUNNEL_HEADER_LEN:]


def _get_broadcast_targets(port: int) -> list[tuple[str, int]]:
    targets: list[tuple[str, int]] = [("255.255.255.255", port), ("127.0.0.1", port)]

    def _add_bcast(addr: str) -> None:
        if addr and addr != "0.0.0.0" and not addr.startswith("127."):
            item = (addr, port)
            if item not in targets:
                targets.append(item)

    # 1. Enumerate all active IPv4 interfaces via SIOCGIFADDR / SIOCGIFBRDADDR (immune to VPN/TUN default routes)
    if fcntl is not None and hasattr(socket, "if_nameindex"):
        probe_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            for _, ifname in socket.if_nameindex():
                if ifname.startswith(("lo", "tun", "utun", "singbox", "wg")):
                    continue
                ifreq = struct.pack("256s", ifname.encode("utf-8")[:15])
                try:
                    ip = socket.inet_ntoa(fcntl.ioctl(probe_sock.fileno(), 0x8915, ifreq)[20:24])
                except OSError:
                    continue
                if ip.startswith("127."):
                    continue
                try:
                    brd = socket.inet_ntoa(fcntl.ioctl(probe_sock.fileno(), 0x8919, ifreq)[20:24])
                    if brd and brd != "0.0.0.0" and brd != ip:
                        _add_bcast(brd)
                        continue
                except OSError:
                    pass
                parts = ip.split(".")
                if len(parts) == 4:
                    _add_bcast(f"{parts[0]}.{parts[1]}.{parts[2]}.255")
        finally:
            probe_sock.close()

    # 2. Fallback UDP route probe (macOS / non-ioctl environments)
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("192.168.1.1", 80))
        local_ip = probe.getsockname()[0]
        probe.close()
        parts = local_ip.split(".")
        if len(parts) == 4 and not local_ip.startswith("127."):
            _add_bcast(f"{parts[0]}.{parts[1]}.{parts[2]}.255")
    except OSError:
        pass
    return targets


def _get_lan_ipv4_prefixes() -> list[str]:
    """Return physical LAN /24 prefixes (e.g. '192.168.9') for routers that drop Wi-Fi UDP broadcast."""
    prefixes: list[str] = []

    def _add_ip(ip: str) -> None:
        parts = ip.split(".")
        if len(parts) == 4 and not ip.startswith(("127.", "169.254.")):
            pref = f"{parts[0]}.{parts[1]}.{parts[2]}"
            if pref not in prefixes:
                prefixes.append(pref)

    if fcntl is not None and hasattr(socket, "if_nameindex"):
        probe_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            for _, ifname in socket.if_nameindex():
                if ifname.startswith(("lo", "docker", "br-", "veth", "tun", "utun", "singbox", "wg")):
                    continue
                ifreq = struct.pack("256s", ifname.encode("utf-8")[:15])
                try:
                    ip = socket.inet_ntoa(fcntl.ioctl(probe_sock.fileno(), 0x8915, ifreq)[20:24])
                    _add_ip(ip)
                except OSError:
                    continue
        finally:
            probe_sock.close()

    if not prefixes:
        try:
            probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            probe.connect(("192.168.1.1", 80))
            _add_ip(probe.getsockname()[0])
            probe.close()
        except OSError:
            pass
    return prefixes


def discover_lan_pens_sync(
    port: int = settings.lan_default_port,
    timeout: float = 0.85,
) -> list[dict[str, Any]]:
    """Broadcast + ARP/unicast-sweep OF_DISCOVER_V1 over LAN UDP and collect responding pens."""
    found_by_key: dict[str, dict[str, Any]] = {}
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 262144)
        except OSError:
            pass
        sock.setblocking(False)
        sock.bind(("0.0.0.0", 0))

        def _drain_replies() -> None:
            while True:
                try:
                    data, addr = sock.recvfrom(4096)
                except (BlockingIOError, OSError):
                    break
                try:
                    info = json.loads(data.decode("utf-8", errors="replace"))
                except json.JSONDecodeError:
                    continue
                if info.get("magic") != "OF_HERE_V1":
                    continue
                sender_ip = addr[0]
                lan_ips = info.get("lan_ips") or [sender_ip]
                best_ip = sender_ip if sender_ip != "127.0.0.1" else (lan_ips[0] if lan_ips else sender_ip)
                dev_port = int(info.get("port") or port)
                dedup_key = f"{best_ip}:{dev_port}"
                found_by_key[dedup_key] = {
                    "host": best_ip,
                    "port": dev_port,
                    "model": info.get("model") or "Youdao Pen",
                    "sku": info.get("sku") or "",
                    "arch": info.get("arch") or "aarch64",
                    "platform_id": info.get("platform_id") or "",
                    "lan_ips": lan_ips,
                    "pin_required": bool(info.get("pin_required", True)),
                    "is_mock": False,
                }

        # 1. Subnet + global broadcast probes
        for target in _get_broadcast_targets(port):
            try:
                sock.sendto(b"OF_DISCOVER_V1", target)
            except OSError:
                pass

        # 2. Direct unicast to known ARP table neighbors (handles broadcast-filtering APs instantly)
        try:
            with open("/proc/net/arp", "r", encoding="utf-8") as arp_fp:
                for line in arp_fp.readlines()[1:]:
                    cols = line.split()
                    if cols and not cols[0].startswith("127."):
                        try:
                            sock.sendto(b"OF_DISCOVER_V1", (cols[0], port))
                        except OSError:
                            pass
        except OSError:
            pass

        # 3. Batched /24 unicast sweep across physical LAN subnets (for cold ARP caches on isolated Wi-Fi)
        for pref in _get_lan_ipv4_prefixes()[:2]:
            for batch_start in range(1, 255, 32):
                for host_id in range(batch_start, min(255, batch_start + 32)):
                    try:
                        sock.sendto(b"OF_DISCOVER_V1", (f"{pref}.{host_id}", port))
                    except OSError:
                        pass
                _drain_replies()
                time.sleep(0.008)

        deadline = time.monotonic() + max(0.25, timeout - 0.15)
        while time.monotonic() < deadline:
            _drain_replies()
            if found_by_key and time.monotonic() + 0.35 < deadline:
                # Give any second pen a brief window, then return early for snappy UX
                deadline = time.monotonic() + 0.18
            time.sleep(0.02)
        _drain_replies()
    finally:
        sock.close()

    return list(found_by_key.values())


def raw_fb_to_png(
    raw: bytes,
    width: int,
    height: int,
    bpp: int,
    stride: int,
    fmt: str,
) -> bytes:
    """Convert raw Linux /dev/fb0 xrgb8888 or rgb565 scanout into PNG bytes."""
    if width <= 0 or height <= 0:
        raise ValueError("Invalid framebuffer dimensions")

    if fmt == "xrgb8888" or bpp == 32:
        row_bytes = width * 4
        if stride <= row_bytes:
            buf = raw[: height * row_bytes]
        else:
            chunks = [raw[y * stride : y * stride + row_bytes] for y in range(height)]
            buf = b"".join(chunks)
        img = Image.frombytes("RGB", (width, height), buf, "raw", "BGRX")
    elif fmt == "rgb565" or bpp == 16:
        row_bytes = width * 2
        rgb = bytearray(width * height * 3)
        out_idx = 0
        for y in range(height):
            base = y * (stride if stride >= row_bytes else row_bytes)
            for x in range(width):
                off = base + x * 2
                if off + 1 >= len(raw):
                    break
                val = raw[off] | (raw[off + 1] << 8)
                rgb[out_idx] = ((val >> 11) & 0x1F) * 255 // 31
                rgb[out_idx + 1] = ((val >> 5) & 0x3F) * 255 // 63
                rgb[out_idx + 2] = (val & 0x1F) * 255 // 31
                out_idx += 3
        img = Image.frombytes("RGB", (width, height), bytes(rgb))
    else:
        raise ValueError(f"Unsupported framebuffer format: {fmt} (bpp={bpp})")

    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def parse_screen_hint(screen_hint: str) -> Optional[tuple[int, int]]:
    raw = (screen_hint or "").strip()
    if ":" in raw:
        raw = raw.split(":", 1)[1]
    if "x" in raw:
        parts = raw.split("x", 1)
        try:
            w, h = int(parts[0]), int(parts[1])
            if w > 0 and h > 0:
                return w, h
        except ValueError:
            pass
    return None


def normalize_pen_screenshot(
    png_bytes: bytes,
    source: str,
    screen_hint: str = "",
) -> tuple[bytes, int, int]:
    """Normalize Stock Weston portrait DSI scanout (e.g. P5 480x960 transform=270) to upright landscape."""
    img = Image.open(io.BytesIO(png_bytes))
    w, h = img.width, img.height
    hint = parse_screen_hint(screen_hint)

    if hint and hint[0] > hint[1] and h == hint[0] and w >= hint[1]:
        target_w, target_h = hint
        if w > target_h:
            left = (w - target_h) // 2
            img = img.crop((left, 0, left + target_h, h))
        img = img.transpose(Image.Transpose.ROTATE_270)
        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue(), img.width, img.height

    if source == "weston-screenshooter" and h > int(w * 1.3):
        img = img.transpose(Image.Transpose.ROTATE_270)
        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue(), img.width, img.height

    return png_bytes, w, h


class LanPenClient:
    """Direct LAN WebSocket client speaking of-agent's 9-byte TunnelFrame protocol."""

    def __init__(self, session_id: str, host: str, port: int, pin: str) -> None:
        self.session_id = session_id
        self.host = host
        self.port = port
        self.pin = pin
        self.is_mock = False
        self.conn_id: int = 1
        self.device_info: dict[str, Any] = {}
        self._ws: Any = None
        self._recv_task: Optional[asyncio.Task] = None
        self._next_stream_id = 1
        self._streams: dict[int, asyncio.Queue[tuple[int, bytes]]] = {}
        self._write_lock = asyncio.Lock()

    async def connect(self, timeout: float = 5.0) -> None:
        url = f"ws://{self.host}:{self.port}/ws/lan?pin={quote(self.pin)}"
        try:
            self._ws = await asyncio.wait_for(
                websockets.connect(url, max_size=16 * 1024 * 1024),
                timeout=timeout,
            )
            welcome_raw = await asyncio.wait_for(self._ws.recv(), timeout=timeout)
            if isinstance(welcome_raw, str):
                welcome = json.loads(welcome_raw)
                self.conn_id = int(welcome.get("conn_id", 1))
                self.device_info = welcome.get("device") or {}
        except websockets.exceptions.InvalidStatus as exc:
            status_code = getattr(getattr(exc, "response", None), "status_code", None)
            if status_code == 401:
                raise PermissionError("词典笔 PIN 码校验失败 (401 Unauthorized)") from exc
            raise ConnectionError(f"连接词典笔失败: HTTP {status_code}") from exc
        except asyncio.TimeoutError as exc:
            raise TimeoutError(f"连接词典笔 {self.host}:{self.port} 超时") from exc
        except OSError as exc:
            raise ConnectionError(f"无法连接到词典笔 {self.host}:{self.port}: {exc}") from exc

        self._recv_task = asyncio.create_task(self._recv_loop())

    async def _recv_loop(self) -> None:
        try:
            async for msg in self._ws:
                if isinstance(msg, (bytes, bytearray)):
                    decoded = decode_frame(bytes(msg))
                    if not decoded:
                        continue
                    kind, _cid, stream_id, payload = decoded
                    if kind == FRAME_PING:
                        continue
                    q = self._streams.get(stream_id)
                    if q is not None:
                        await q.put((kind, payload))
        except Exception:
            pass
        finally:
            for q in list(self._streams.values()):
                await q.put((FRAME_ERROR, b"LAN WebSocket connection closed"))

    def _alloc_stream(self) -> tuple[int, asyncio.Queue[tuple[int, bytes]]]:
        sid = self._next_stream_id
        self._next_stream_id += 1
        q: asyncio.Queue[tuple[int, bytes]] = asyncio.Queue()
        self._streams[sid] = q
        return sid, q

    async def _send_frame(self, kind: int, stream_id: int, payload: bytes = b"") -> None:
        if self._ws is None:
            raise ConnectionError("WebSocket 未连接")
        async with self._write_lock:
            await self._ws.send(encode_frame(kind, self.conn_id, stream_id, payload))

    async def exec_cmd(self, cmd: str, timeout: float = 12.0) -> ExecResult:
        t0 = time.monotonic()
        sid, q = self._alloc_stream()
        try:
            ctrl = json.dumps({"op": "exec", "cmd": cmd}).encode("utf-8")
            await self._send_frame(FRAME_CONTROL, sid, ctrl)
            chunks: list[bytes] = []
            exit_code = 0
            while True:
                kind, payload = await asyncio.wait_for(q.get(), timeout=timeout)
                if kind == FRAME_DATA:
                    chunks.append(payload)
                elif kind == FRAME_CONTROL:
                    c = json.loads(payload.decode("utf-8", errors="replace"))
                    if c.get("op") == "exec_exit":
                        exit_code = int(c.get("code", 0))
                elif kind == FRAME_EOF:
                    break
                elif kind == FRAME_ERROR:
                    raise RuntimeError(payload.decode("utf-8", errors="replace"))
            dur_ms = int((time.monotonic() - t0) * 1000)
            return ExecResult(
                exit_code=exit_code,
                output=b"".join(chunks).decode("utf-8", errors="replace"),
                duration_ms=dur_ms,
            )
        finally:
            self._streams.pop(sid, None)

    async def read_file(self, path: str, timeout: float = 12.0) -> FileReadResult:
        sid, q = self._alloc_stream()
        try:
            ctrl = json.dumps({"op": "file_get", "path": path}).encode("utf-8")
            await self._send_frame(FRAME_CONTROL, sid, ctrl)
            chunks: list[bytes] = []
            size = 0
            mode = 0o644
            sha256 = ""
            while True:
                kind, payload = await asyncio.wait_for(q.get(), timeout=timeout)
                if kind == FRAME_CONTROL:
                    c = json.loads(payload.decode("utf-8", errors="replace"))
                    if c.get("op") == "file_meta":
                        size = int(c.get("size", 0))
                        mode = int(c.get("mode", 0o644))
                        sha256 = str(c.get("sha256", ""))
                elif kind == FRAME_DATA:
                    chunks.append(payload)
                elif kind == FRAME_EOF:
                    break
                elif kind == FRAME_ERROR:
                    raise FileNotFoundError(payload.decode("utf-8", errors="replace"))
            data = b"".join(chunks)
            return FileReadResult(
                path=path,
                size=size or len(data),
                mode=mode,
                sha256=sha256,
                data=data,
            )
        finally:
            self._streams.pop(sid, None)

    async def write_file(
        self, path: str, data: bytes, mode: int = 0o644, timeout: float = 20.0
    ) -> str:
        sid, q = self._alloc_stream()
        try:
            ctrl = json.dumps(
                {"op": "file_put", "path": path, "mode": mode, "size": len(data)}
            ).encode("utf-8")
            await self._send_frame(FRAME_CONTROL, sid, ctrl)
            for i in range(0, len(data), 32768):
                await self._send_frame(FRAME_DATA, sid, data[i : i + 32768])
            await self._send_frame(FRAME_EOF, sid, b"")

            while True:
                kind, payload = await asyncio.wait_for(q.get(), timeout=timeout)
                if kind == FRAME_EOF:
                    return payload.decode("utf-8", errors="replace") or "ok"
                if kind == FRAME_ERROR:
                    raise RuntimeError(payload.decode("utf-8", errors="replace"))
        finally:
            self._streams.pop(sid, None)

    async def capture_screenshot(self, timeout: float = 10.0) -> ScreenshotResult:
        sid, q = self._alloc_stream()
        try:
            ctrl = json.dumps({"op": "screen_shot"}).encode("utf-8")
            await self._send_frame(FRAME_CONTROL, sid, ctrl)
            chunks: list[bytes] = []
            meta: dict[str, Any] = {}
            while True:
                kind, payload = await asyncio.wait_for(q.get(), timeout=timeout)
                if kind == FRAME_CONTROL:
                    c = json.loads(payload.decode("utf-8", errors="replace"))
                    if c.get("op") == "shot_meta":
                        meta = c
                elif kind == FRAME_DATA:
                    chunks.append(payload)
                elif kind == FRAME_EOF:
                    break
                elif kind == FRAME_ERROR:
                    raise RuntimeError(payload.decode("utf-8", errors="replace"))

            raw = b"".join(chunks)
            fmt = str(meta.get("format", "png"))
            source = str(meta.get("source", "pen"))
            screen_hint = str(self.device_info.get("screen_hint") or "")
            if fmt == "png":
                norm_bytes, norm_w, norm_h = normalize_pen_screenshot(
                    raw, source=source, screen_hint=screen_hint
                )
                return ScreenshotResult(
                    png_bytes=norm_bytes,
                    width=norm_w,
                    height=norm_h,
                    source=source,
                )
            width = int(meta.get("width", 0))
            height = int(meta.get("height", 0))
            bpp = int(meta.get("bpp", 32))
            stride = int(meta.get("stride", width * (bpp // 8)))
            png_bytes = raw_fb_to_png(raw, width, height, bpp, stride, fmt)
            norm_bytes, norm_w, norm_h = normalize_pen_screenshot(
                png_bytes, source=source, screen_hint=screen_hint
            )
            return ScreenshotResult(
                png_bytes=norm_bytes,
                width=norm_w,
                height=norm_h,
                source=source,
            )
        finally:
            self._streams.pop(sid, None)

    async def agent_ipc(self, req: dict[str, Any], timeout: float = 8.0) -> dict[str, Any]:
        sid, q = self._alloc_stream()
        try:
            ctrl = json.dumps({"op": "agent_ipc", "req_json": json.dumps(req)}).encode("utf-8")
            await self._send_frame(FRAME_CONTROL, sid, ctrl)
            chunks: list[bytes] = []
            while True:
                kind, payload = await asyncio.wait_for(q.get(), timeout=timeout)
                if kind == FRAME_DATA:
                    chunks.append(payload)
                elif kind == FRAME_EOF:
                    break
                elif kind == FRAME_ERROR:
                    raise RuntimeError(payload.decode("utf-8", errors="replace"))
            text = b"".join(chunks).decode("utf-8", errors="replace").strip()
            return json.loads(text) if text else {"ok": False, "error": "Empty IPC response"}
        finally:
            self._streams.pop(sid, None)

    async def install_and_launch_amr(
        self, amr_bytes: bytes, app_id: str, page: str = "index"
    ) -> tuple[str, ScreenshotResult]:
        safe_id = "".join(c if c.isalnum() or c in "._-" else "_" for c in app_id)
        remote_tmp = f"/tmp/of_{safe_id}.amr"
        await self.write_file(remote_tmp, amr_bytes, mode=0o644)
        cmd = (
            "CLI=/userdisk/openfalcon/current/bin/miniapp_cli; "
            '[ -x "$CLI" ] || CLI=$(ls -1 /userdisk/openfalcon/slots/*/bin/miniapp_cli 2>/dev/null | tail -n 1); '
            '[ -n "$CLI" ] && [ -x "$CLI" ] || CLI=miniapp_cli; '
            f'"$CLI" install {shlex.quote(remote_tmp)} && '
            f"rm -f {shlex.quote(remote_tmp)} && "
            f'"$CLI" start {shlex.quote(safe_id)} {shlex.quote(page)}'
        )
        res = await self.exec_cmd(cmd, timeout=20.0)
        if res.exit_code != 0:
            raise RuntimeError(f"安装或启动失败 (exit={res.exit_code}): {res.output}")
        await asyncio.sleep(0.6)
        shot = await self.capture_screenshot()
        return res.output.strip() or f"Installed & started {safe_id}", shot

    async def close(self) -> None:
        if self._recv_task is not None:
            self._recv_task.cancel()
        if self._ws is not None:
            try:
                await self._ws.close()
            except Exception:
                pass
