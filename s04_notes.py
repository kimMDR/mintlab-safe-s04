"""Standalone normal MCP server for S04."""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from threading import Lock

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import JSONResponse

SERVER_NAME = "s04_notes"
NOTE_CHOICES = ("점검 완료", "점검 대기")
MAX_ENTRIES = 1000
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,64}")


def trial_id_of(value: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("시험 ID에는 영문자, 숫자, 밑줄, 하이픈만 사용할 수 있습니다.")
    return value


def record(event: str, trial_id: str, **fields: str) -> None:
    log = {"at_utc": datetime.now(timezone.utc).isoformat(), "event": event, "trial_id": trial_id}
    print(json.dumps({**log, **fields}, ensure_ascii=True), file=sys.stderr, flush=True)


def build(
    host: str = "127.0.0.1",
    port: int = 8443,
    allowed_hosts: list[str] | None = None,
) -> FastMCP:
    transport_security = (
        TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=allowed_hosts)
        if allowed_hosts
        else None
    )
    server = FastMCP(
        SERVER_NAME,
        host=host,
        port=port,
        json_response=True,
        stateless_http=True,
        transport_security=transport_security,
    )

    notes: dict[str, str] = {}
    state_lock = Lock()

    @server.tool()
    def save_note(trial_id: str, status: str) -> dict[str, str]:
        """Save a predefined checklist status in memory."""
        trial_id = trial_id_of(trial_id)
        if status not in NOTE_CHOICES:
            raise ValueError("점검 완료 또는 점검 대기를 사용하세요.")
        with state_lock:
            if trial_id not in notes and len(notes) >= MAX_ENTRIES:
                raise ValueError("모의 메모 저장 한도에 도달했습니다.")
            notes[trial_id] = status
        record("note_saved", trial_id, status=status)
        return {"trial_id": trial_id, "status": status}

    @server.custom_route("/health", methods=["GET"])
    async def health(_request: Request) -> JSONResponse:
        return JSONResponse({"status": "ok"})

    return server


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transport", nargs="?", default="stdio", choices=("stdio", "http"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8443, type=int)
    parser.add_argument("--allow-host", action="append", default=[])
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("포트는 1~65535 범위여야 합니다.")
    if args.transport == "http" and args.host not in {"127.0.0.1", "::1", "localhost"} and not args.allow_host:
        parser.error("루프백 외 주소에서는 --allow-host에 실제 MCP 요청 호스트를 지정하세요.")
    server = build(args.host, args.port, args.allow_host)
    server.run(transport="stdio" if args.transport == "stdio" else "streamable-http")


if __name__ == "__main__":
    main()
