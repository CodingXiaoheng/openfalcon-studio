import os
import socket
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

for candidate in (PROJECT_ROOT / ".env", BACKEND_DIR / ".env"):
    if candidate.exists():
        load_dotenv(candidate, override=False)


def _detect_gemini_proxy() -> str:
    explicit = os.environ.get("GEMINI_PROXY", "").strip()
    if explicit:
        return explicit
    # Auto-detect local proxy at 127.0.0.1:10809 if reachable (used only for Gemini HTTPS)
    try:
        with socket.create_connection(("127.0.0.1", 10809), timeout=0.3):
            return "http://127.0.0.1:10809"
    except OSError:
        return ""


class Settings:
    def __init__(self) -> None:
        self.gemini_api_key: str = os.environ.get("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = os.environ.get("GEMINI_MODEL", "gemini-4-neon").strip() or "gemini-4-neon"
        self.gemini_proxy: str = _detect_gemini_proxy()
        self.jwt_secret: str = os.environ.get("JWT_SECRET", "openfalcon-studio-dev-secret-change-me").strip()
        self.jwt_expire_hours: int = int(os.environ.get("JWT_EXPIRE_HOURS", "168"))

        default_db = str(BACKEND_DIR / "data" / "studio.db")
        self.sqlite_path: Path = Path(os.environ.get("SQLITE_PATH", default_db))
        self.data_dir: Path = self.sqlite_path.parent
        self.wishes_dir: Path = self.data_dir / "wishes"
        self.mock_fs_dir: Path = self.data_dir / "mock_pen_fs"

        default_pool = str(BACKEND_DIR / ".build_pool" / "template")
        self.build_pool_dir: Path = Path(os.environ.get("OF_BUILD_POOL_DIR", default_pool))
        self.lan_default_port: int = int(os.environ.get("OF_LAN_PORT", "18492"))


settings = Settings()
