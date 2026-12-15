from dataclasses import dataclass
from typing import Any, Protocol


@dataclass
class ExecResult:
    exit_code: int
    output: str
    duration_ms: int


@dataclass
class FileReadResult:
    path: str
    size: int
    mode: int
    sha256: str
    data: bytes


@dataclass
class ScreenshotResult:
    png_bytes: bytes
    width: int
    height: int
    source: str


class PenTransport(Protocol):
    session_id: str
    host: str
    port: int
    is_mock: bool
    device_info: dict[str, Any]

    async def exec_cmd(self, cmd: str, timeout: float = 12.0) -> ExecResult: ...

    async def read_file(self, path: str, timeout: float = 12.0) -> FileReadResult: ...

    async def write_file(
        self, path: str, data: bytes, mode: int = 0o644, timeout: float = 20.0
    ) -> str: ...

    async def capture_screenshot(self, timeout: float = 10.0) -> ScreenshotResult: ...

    async def agent_ipc(self, req: dict[str, Any], timeout: float = 8.0) -> dict[str, Any]: ...

    async def install_and_launch_amr(
        self, amr_bytes: bytes, app_id: str, page: str = "index"
    ) -> tuple[str, ScreenshotResult]: ...

    async def close(self) -> None: ...
