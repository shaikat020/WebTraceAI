from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
from pathlib import Path
from typing import Callable

if os.path.isdir("/opt/pydeps") and "/opt/pydeps" not in sys.path:
    sys.path.insert(0, "/opt/pydeps")

SOCKET_PATH = os.environ.get("MC4_SOCKET_PATH", "/tmp/mc4.sock")
OUTPUT_DIR = Path(os.environ.get("MC4_OUTPUT_DIR", "/app/output"))


def _wait_and_query_daemon(payload: dict, wait_timeout_s: float = 180.0, read_timeout_s: float = 28.0) -> dict:
    deadline = time.monotonic() + wait_timeout_s
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        if os.path.exists(SOCKET_PATH):
            try:
                sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                sock.settimeout(read_timeout_s)
                sock.connect(SOCKET_PATH)
                with sock:
                    sock.sendall((json.dumps(payload) + "\n").encode("utf-8"))
                    chunks: list[bytes] = []
                    while True:
                        data = sock.recv(65536)
                        if not data:
                            break
                        chunks.append(data)
                        if b"\n" in data:
                            break
                raw = b"".join(chunks).decode("utf-8", errors="replace").strip()
                if raw:
                    return json.loads(raw.splitlines()[0])
            except Exception as exc:
                last_err = exc
        time.sleep(0.25)

    raise RuntimeError(f"Daemon unavailable at {SOCKET_PATH}: {last_err}")


def write_output(find_id: str, answer: str, source_urls: list[str], output_dir: Path = OUTPUT_DIR) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"{find_id}_output.json"
    safe_answer = str(answer or "").strip()
    safe_urls = [str(u).strip() for u in (source_urls or []) if str(u).strip()] if safe_answer else []
    payload = {
        "answer": safe_answer,
        "source_urls": safe_urls,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def _daemon_process_running() -> bool:
    """Return True if daemon.py is running as an active OS process."""
    proc_dir = Path("/proc")
    if not proc_dir.is_dir():
        return False
    for entry in proc_dir.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            cmdline = (entry / "cmdline").read_bytes()
        except OSError:
            continue
        if b"daemon.py" in cmdline:
            return True
    return False


def _run_standalone(payload: dict) -> dict:
    """Fallback when app.py is invoked directly without a background daemon."""
    import daemon as mc4_daemon

    engine = mc4_daemon.LocalQwenEngine()
    return mc4_daemon.process_query(
        description=str(payload.get("description", "")),
        url=str(payload.get("url", "")),
        llm_fn=engine.generate,
    )


def resolve_task(
    payload: dict,
    socket_path: str = SOCKET_PATH,
    daemon_check: Callable[[], bool] = _daemon_process_running,
    query_daemon: Callable[[dict], dict] = _wait_and_query_daemon,
    run_standalone: Callable[[dict], dict] = _run_standalone,
) -> dict:
    """Use the warm daemon when available, or run Qwen in-process if CMD was overridden."""
    if os.path.exists(socket_path) or daemon_check():
        return query_daemon(payload)
    return run_standalone(payload)


def main() -> int:
    parser = argparse.ArgumentParser(description="WebTrace AI Match 4 CLI client")
    parser.add_argument("--find-id", required=True, help="Task identifier, e.g. find_03")
    parser.add_argument("--description", required=True, help="Natural-language retrieval request")
    parser.add_argument("--url", required=True, help="Starting webpage URL")
    args, _ = parser.parse_known_args()

    answer = ""
    source_urls: list[str] = []
    try:
        resp = resolve_task(
            {
                "find_id": args.find_id,
                "description": args.description,
                "url": args.url,
            }
        )
        answer = str(resp.get("answer", "") or "").strip()
        raw_urls = resp.get("source_urls", [])
        if isinstance(raw_urls, list):
            source_urls = [str(u).strip() for u in raw_urls if str(u).strip()]
    except Exception:
        answer = ""
        source_urls = []

    write_output(args.find_id, answer, source_urls)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
