import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("studio_test")
    os.environ["SQLITE_PATH"] = str(tmp / "test_studio.db")
    os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-only"
    from app.config import settings
    from app.database import init_db
    from app.main import app

    settings.sqlite_path = tmp / "test_studio.db"
    settings.data_dir = tmp
    settings.wishes_dir = tmp / "wishes"
    settings.mock_fs_dir = tmp / "mock_pen_fs"
    init_db()
    with TestClient(app) as tc:
        yield tc


def test_health(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["service"] == "openfalcon-studio"


def test_auth_and_saved_devices_crud(client: TestClient):
    # 1. Unauthorized check (401)
    r_unauth = client.get("/api/auth/me")
    assert r_unauth.status_code == 401

    # 2. Boundary: invalid username / short password
    r_bad = client.post("/api/auth/register", json={"username": "a", "password": "123"})
    assert r_bad.status_code == 422

    # 3. Register + login
    r_reg = client.post("/api/auth/register", json={"username": "stu_dev_01", "password": "secret123"})
    assert r_reg.status_code == 200
    token = r_reg.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    r_me = client.get("/api/auth/me", headers=headers)
    assert r_me.status_code == 200
    assert r_me.json()["user"]["username"] == "stu_dev_01"

    # 4. Saved devices CRUD
    r_list0 = client.get("/api/saved-devices", headers=headers)
    assert r_list0.status_code == 200
    assert len(r_list0.json()["items"]) >= 1

    r_add = client.post(
        "/api/saved-devices",
        headers=headers,
        json={"name": "宿舍 P5", "host": "192.168.9.88", "port": 18492, "pin_hint": "123456"},
    )
    assert r_add.status_code == 200
    dev_id = r_add.json()["item"]["id"]

    r_upd = client.put(
        f"/api/saved-devices/{dev_id}",
        headers=headers,
        json={"name": "宿舍 P5 (已改名)"},
    )
    assert r_upd.status_code == 200
    assert r_upd.json()["item"]["name"] == "宿舍 P5 (已改名)"

    r_del = client.delete(f"/api/saved-devices/{dev_id}", headers=headers)
    assert r_del.status_code == 200


def test_mock_sandbox_four_boundaries_and_fs(client: TestClient):
    # Discover includes mock virtual P5
    r_disc = client.post("/api/devices/discover", json={"port": 18492})
    assert r_disc.status_code == 200
    assert any(d["host"] == "mock" for d in r_disc.json()["devices"])

    # Wrong PIN rejected with 401
    r_wrong = client.post(
        "/api/devices/connect",
        json={"host": "mock", "port": 18492, "pin": "999999"},
    )
    assert r_wrong.status_code == 401

    # Connect mock P5
    r_conn = client.post(
        "/api/devices/connect",
        json={"host": "mock", "port": 18492, "pin": "000000"},
    )
    assert r_conn.status_code == 200
    sid = r_conn.json()["session_id"]
    png_bytes = base64.b64decode(r_conn.json()["screenshot_b64"])
    assert png_bytes.startswith(b"\x89PNG")

    # Boundary 1: Empty command
    r_empty = client.post("/api/debug/exec", json={"session_id": sid, "cmd": "   "})
    assert r_empty.status_code == 400

    # Boundary 2: Oversized / illegal command
    r_long = client.post("/api/debug/exec", json={"session_id": sid, "cmd": "x" * 600})
    assert r_long.status_code == 422

    # Boundary 3: Destructive command guardrail
    r_guard = client.post("/api/debug/exec", json={"session_id": sid, "cmd": "rm -rf /"})
    assert r_guard.status_code == 400
    assert "拦截" in r_guard.json()["detail"]

    # Boundary 4: Unreachable LAN host timeout/connect failure
    r_unreach = client.post(
        "/api/devices/connect",
        json={"host": "192.0.2.1", "port": 18492, "pin": "123456"},
    )
    assert r_unreach.status_code in (502, 504)

    # Normal exec + fs + apps + stats
    r_exec = client.post("/api/debug/exec", json={"session_id": sid, "cmd": "uname -a"})
    assert r_exec.status_code == 200
    assert "aarch64" in r_exec.json()["output"]

    r_ls = client.get(f"/api/fs/list?session_id={sid}&path=/userdisk")
    assert r_ls.status_code == 200
    assert len(r_ls.json()["entries"]) >= 1

    r_apps = client.get(f"/api/fs/apps?session_id={sid}")
    assert r_apps.status_code == 200
    assert len(r_apps.json()["apps"]) >= 1

    r_stats = client.get(f"/api/stats/overview?session_id={sid}")
    assert r_stats.status_code == 200
    assert r_stats.json()["pen_telemetry"]["connected"] is True

    # Deploy seeded wish #1 onto mock P5 (auto-compiles sample vue_source with SDK build pool)
    r_dep = client.post("/api/wishes/1/deploy", json={"session_id": sid})
    assert r_dep.status_code == 200
    dep_png = base64.b64decode(r_dep.json()["screenshot_b64"])
    assert dep_png.startswith(b"\x89PNG")


def test_real_of_agent_lan_wire_protocol():
    """Spawn x86_64 of-agent in LAN mode and verify UDP discovery + WebSocket TunnelFrame Exec/FileGet."""
    agent_bin = Path("/home/xiaoheng/Documents/youdao/OpenPenOS/openfalcon-hub/target/x86_64-unknown-linux-musl/release/of-agent")
    if not agent_bin.exists():
        pytest.skip("x86_64 of-agent binary not built")

    # Pick an available TCP/UDP port
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()

    with tempfile.TemporaryDirectory() as td:
        env = os.environ.copy()
        env["OPENFALCON_AGENT_SOCKET"] = str(Path(td) / "of-agent.sock")
        env["OPENFALCON_STORAGE_ROOT"] = str(Path(td) / "storage")
        env["OPENFALCON_NO_WATCHDOG"] = "1"
        env["OPENFALCON_LAN_PORT"] = str(port)
        env["OPENFALCON_LAN_PIN"] = "654321"

        proc = subprocess.Popen(
            [str(agent_bin), "daemon"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        try:
            from app.lan_client import LanPenClient, discover_lan_pens_sync

            discovered = []
            for _ in range(15):
                discovered = discover_lan_pens_sync(port=port, timeout=0.3)
                if discovered:
                    break
                time.sleep(0.2)
            assert len(discovered) >= 1, "UDP OF_DISCOVER_V1 failed to find local of-agent"

            import asyncio

            async def _exercise():
                c = LanPenClient("test-lan", "127.0.0.1", port, "654321")
                await c.connect(timeout=4.0)
                try:
                    ex = await c.exec_cmd("echo hello_openfalcon_lan")
                    assert ex.exit_code == 0
                    assert "hello_openfalcon_lan" in ex.output

                    test_file = Path(td) / "probe.txt"
                    test_file.write_text("lan-wire-ok", encoding="utf-8")
                    fr = await c.read_file(str(test_file))
                    assert fr.data == b"lan-wire-ok"
                finally:
                    await c.close()

            asyncio.run(_exercise())
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()


def test_weston_portrait_screenshot_normalization_and_broadcast_targets():
    import io
    from PIL import Image
    from app.lan_client import _get_broadcast_targets, normalize_pen_screenshot

    targets = _get_broadcast_targets(18492)
    assert ("255.255.255.255", 18492) in targets
    assert ("127.0.0.1", 18492) in targets

    # Simulate Stock P5 480x960 DSI buffer (active 266x960 centered at x=107..373, transform=270)
    buf = io.BytesIO()
    im = Image.new("RGB", (480, 960), (0, 0, 0))
    im.putpixel((107, 0), (255, 0, 0))  # top-right before 270CW -> top-right (959, 0) or top-left?
    im.save(buf, format="PNG")
    norm_png, w, h = normalize_pen_screenshot(
        buf.getvalue(), source="weston-screenshooter", screen_hint="cfg:960x266"
    )
    assert (w, h) == (960, 266)
    assert norm_png.startswith(b"\x89PNG")

    # Already-landscape 960x266 OpenFalcon screenshot stays untouched
    buf2 = io.BytesIO()
    Image.new("RGB", (960, 266), (10, 20, 30)).save(buf2, format="PNG")
    raw2 = buf2.getvalue()
    norm2, w2, h2 = normalize_pen_screenshot(
        raw2, source="openfalcon:/capture", screen_hint="cfg:960x266"
    )
    assert (w2, h2) == (960, 266)
    assert norm2 == raw2


def test_parse_installed_apps_openfalcon_and_stock_formats():
    from app.routers.fs_router import _parse_installed_apps_output

    openfalcon_raw = json.dumps(
        {
            "ret": 0,
            "code": 0,
            "packages": [
                {
                    "appid": "8080261207849201",
                    "appName": "OpenFalcon",
                    "version": "0.2.10",
                    "showOnDesktop": True,
                }
            ],
        }
    )
    parsed_of = _parse_installed_apps_output(openfalcon_raw)
    assert parsed_of == [
        {
            "appID": "8080261207849201",
            "name": "OpenFalcon",
            "version": "0.2.10",
            "showOnDesktop": True,
        }
    ]

    stock_raw = json.dumps(
        {
            "packages": [
                {
                    "appid": "8080222437664451",
                    "name": "有道词典",
                    "version": "2.1.0",
                    "b": True,
                }
            ]
        }
    )
    parsed_stock = _parse_installed_apps_output(stock_raw)
    assert parsed_stock == [
        {
            "appID": "8080222437664451",
            "name": "有道词典",
            "version": "2.1.0",
            "showOnDesktop": True,
        }
    ]
