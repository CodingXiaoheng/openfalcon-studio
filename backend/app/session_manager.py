import uuid
from typing import Optional

from fastapi import HTTPException

from .lan_client import LanPenClient
from .mock_pen import MockPenSandbox
from .pen_transport import PenTransport


class SessionManager:
    def __init__(self) -> None:
        self._sessions: dict[str, PenTransport] = {}

    async def connect(self, host: str, port: int, pin: str) -> PenTransport:
        h = host.strip()
        p = pin.strip()
        if not h:
            raise HTTPException(status_code=400, detail="设备主机地址不能为空")
        if not p:
            raise HTTPException(status_code=400, detail="配对 PIN 码不能为空")

        sid = uuid.uuid4().hex[:12]
        if h.lower() == "mock":
            try:
                client: PenTransport = MockPenSandbox(session_id=sid, pin=p)
            except PermissionError as exc:
                raise HTTPException(status_code=401, detail=str(exc)) from exc
            self._sessions[sid] = client
            return client

        lan = LanPenClient(session_id=sid, host=h, port=port, pin=p)
        try:
            await lan.connect(timeout=5.0)
        except PermissionError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        except TimeoutError as exc:
            raise HTTPException(status_code=504, detail=str(exc)) from exc
        except ConnectionError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        self._sessions[sid] = lan
        return lan

    def get(self, session_id: Optional[str]) -> PenTransport:
        if not session_id or session_id not in self._sessions:
            raise HTTPException(
                status_code=404,
                detail="设备调试会话不存在或已断开，请先在首页连接词典笔",
            )
        return self._sessions[session_id]

    async def close(self, session_id: str) -> bool:
        client = self._sessions.pop(session_id, None)
        if client is None:
            return False
        await client.close()
        return True


session_manager = SessionManager()
