import sqlite3
import time
from contextlib import contextmanager
from typing import Iterator
from .config import settings


def get_connection() -> sqlite3.Connection:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(settings.sqlite_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.wishes_dir.mkdir(parents=True, exist_ok=True)
    settings.mock_fs_dir.mkdir(parents=True, exist_ok=True)

    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS saved_devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                name TEXT NOT NULL,
                host TEXT NOT NULL,
                port INTEGER NOT NULL DEFAULT 18492,
                pin_hint TEXT NOT NULL DEFAULT '',
                model TEXT NOT NULL DEFAULT 'Youdao Dictionary Pen P5',
                last_connected_at INTEGER NOT NULL DEFAULT 0,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS command_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                device_label TEXT NOT NULL,
                cmd TEXT NOT NULL,
                exit_code INTEGER NOT NULL DEFAULT 0,
                duration_ms INTEGER NOT NULL DEFAULT 0,
                blocked INTEGER NOT NULL DEFAULT 0,
                output_preview TEXT NOT NULL DEFAULT '',
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS wish_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 0,
                title TEXT NOT NULL,
                prompt TEXT NOT NULL,
                target_profile TEXT NOT NULL DEFAULT 'p5',
                app_id TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                stage_text TEXT NOT NULL DEFAULT '排队中',
                heal_rounds INTEGER NOT NULL DEFAULT 0,
                compile_ok INTEGER NOT NULL DEFAULT 0,
                verify_report TEXT NOT NULL DEFAULT '',
                vue_source TEXT NOT NULL DEFAULT '',
                amr_path TEXT NOT NULL DEFAULT '',
                amr_size INTEGER NOT NULL DEFAULT 0,
                last_shot_b64 TEXT NOT NULL DEFAULT '',
                error_msg TEXT NOT NULL DEFAULT '',
                created_at INTEGER NOT NULL,
                updated_at INTEGER NOT NULL
            );
            """
        )

        now = int(time.time())
        dev_count = conn.execute("SELECT COUNT(*) FROM saved_devices").fetchone()[0]
        if dev_count == 0:
            conn.execute(
                """
                INSERT INTO saved_devices (user_id, name, host, port, pin_hint, model, last_connected_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (0, "虚拟 P5 调试沙箱", "mock", 18492, "000000", "Youdao Dictionary Pen P5 (Virtual)", now, now),
            )

        cmd_count = conn.execute("SELECT COUNT(*) FROM command_logs").fetchone()[0]
        if cmd_count == 0:
            seed_cmds = [
                ("Youdao P5 (Virtual)", "uname -a", 0, 14, 0, "Linux youdao-p5 4.19.111 #1 SMP aarch64 GNU/Linux", now - 3600),
                ("Youdao P5 (Virtual)", "free -m", 0, 11, 0, "Mem: 492 total, 268 used, 224 free", now - 2400),
                ("Youdao P5 (Virtual)", "miniapp_cli list", 0, 18, 0, "8080261207849201 OpenFalcon Hub", now - 1200),
                ("Youdao P5 (Virtual)", "rm -rf /", 400, 2, 1, "BLOCKED: 高危破坏性指令已被安全护栏拦截", now - 600),
            ]
            conn.executemany(
                """
                INSERT INTO command_logs (user_id, device_label, cmd, exit_code, duration_ms, blocked, output_preview, created_at)
                VALUES (0, ?, ?, ?, ?, ?, ?, ?)
                """,
                seed_cmds,
            )

        wish_count = conn.execute("SELECT COUNT(*) FROM wish_tasks").fetchone()[0]
        if wish_count == 0:
            sample_vue = (
                "<template>\n"
                "  <div class=\"root\">\n"
                "    <text class=\"title\">OpenFalcon 番茄钟 (示例)</text>\n"
                "    <text class=\"sub\">25:00 · 专注模式就绪</text>\n"
                "  </div>\n"
                "</template>\n\n"
                "<script lang=\"ts\">\n"
                "import { definePage } from \"@openfalcon/sdk\";\n"
                "export default definePage({ data() { return {}; } });\n"
                "</script>\n\n"
                "<style>\n"
                ".root { flex: 1; background-color: #000000; justify-content: center; align-items: center; }\n"
                ".title { color: #FFFFFF; font-size: 28spx; font-weight: bold; }\n"
                ".sub { color: #8AE2B0; font-size: 18spx; margin-top: 8spx; }\n"
                "</style>\n"
            )
            conn.execute(
                """
                INSERT INTO wish_tasks (
                    user_id, title, prompt, target_profile, app_id, status, stage_text,
                    heal_rounds, compile_ok, verify_report, vue_source, amr_path, amr_size,
                    last_shot_b64, error_msg, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    0,
                    "纯黑番茄钟示例",
                    "做一个纯黑底色的词典笔 25 分钟番茄钟，支持开始和重置",
                    "p5",
                    "org.openpen.wish.sample1",
                    "succeeded",
                    "编译与校验通过 (示例模板)",
                    0,
                    1,
                    "[falcon verify] PASSED (sample)",
                    sample_vue,
                    "",
                    4320,
                    "",
                    "",
                    now - 1800,
                    now - 1800,
                ),
            )
