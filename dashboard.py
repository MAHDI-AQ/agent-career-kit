#!/usr/bin/env python3
"""1-command, zero-dependency local web server for Career Tracker.

Usage:
  python dashboard.py                       # serves ./private on 127.0.0.1:8090 & opens browser
  python dashboard.py --demo                # serves sample data from ./examples/software_engineer
  python dashboard.py --lan                 # binds 0.0.0.0 and prints LAN + Smart TV /?tv=1 URL
  python dashboard.py --check               # validates data directory and exits 0/1
  python dashboard.py --stop                # stops a running instance via PID file

100% Python 3.10+ standard library — zero pip installs required.
"""

from __future__ import annotations

import argparse
import errno
import json
import mimetypes
import os
import signal
import socket
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from dashboard.parser import CANONICAL_CSV_HEADERS, parse_dashboard_data, parse_weekend_spec

REPO_ROOT = Path(__file__).resolve().parent
STATIC_DIR = REPO_ROOT / "dashboard" / "static"
DEFAULT_DATA_DIR = REPO_ROOT / "private"
DEMO_DATA_DIR = REPO_ROOT / "examples" / "software_engineer"
PORT_SCAN_START = 8090
PORT_SCAN_END = 8110


def _ensure_private_tracker(data_dir: Path) -> None:
    """Create an empty tracker.csv with canonical headers on first run."""
    data_dir.mkdir(parents=True, exist_ok=True)
    tracker = data_dir / "tracker.csv"
    if not tracker.exists():
        tracker.write_text(",".join(CANONICAL_CSV_HEADERS) + "\n", encoding="utf-8")


def _detect_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return str(s.getsockname()[0])
    except OSError:
        return "127.0.0.1"


def _stop_via_pid_file(pid_file: Path) -> int:
    if not pid_file.is_file():
        print(f"No PID file found at {pid_file}.", file=sys.stderr)
        return 1
    try:
        pid = int(pid_file.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        print(f"Invalid PID file: {pid_file}", file=sys.stderr)
        return 1
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"Stopped Career Tracker (PID {pid}).")
    except ProcessLookupError:
        print(f"Process {pid} is not running; removing stale PID file.")
    except PermissionError as exc:
        print(f"Could not stop PID {pid}: {exc}", file=sys.stderr)
        return 1
    try:
        pid_file.unlink(missing_ok=True)
    except OSError:
        pass
    return 0


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


def _make_handler(
    data_dir: Path,
    static_dir: Path,
    weekend_days: frozenset[int] | None,
    tz_name: str | None,
    demo_mode: bool,
) -> type[BaseHTTPRequestHandler]:
    class CareerTrackerHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Keep terminal output quiet unless debugging
            pass

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _serve_static(self, rel_path: str) -> None:
            if not static_dir.is_dir():
                self._send_json(
                    {"error": "Frontend assets not built. Run npm run build in dashboard/frontend."},
                    status=HTTPStatus.SERVICE_UNAVAILABLE,
                )
                return

            clean = rel_path.lstrip("/") or "index.html"
            candidate = (static_dir / clean).resolve()
            try:
                candidate.relative_to(static_dir.resolve())
            except ValueError:
                self.send_error(HTTPStatus.FORBIDDEN)
                return

            if not candidate.is_file():
                candidate = static_dir / "index.html"
                if not candidate.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return

            mime, _ = mimetypes.guess_type(str(candidate))
            if candidate.suffix == ".js":
                mime = "application/javascript; charset=utf-8"
            elif candidate.suffix == ".css":
                mime = "text/css; charset=utf-8"
            elif candidate.suffix == ".html":
                mime = "text/html; charset=utf-8"
            elif not mime:
                mime = "application/octet-stream"

            body = candidate.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            if candidate.name == "index.html":
                self.send_header("Cache-Control", "no-cache")
            else:
                self.send_header("Cache-Control", "public, max-age=31536000, immutable")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path

            if path == "/api/health":
                data = parse_dashboard_data(
                    data_dir,
                    weekend_days=weekend_days,
                    tz_name=tz_name,
                    demo_mode=demo_mode,
                )
                self._send_json({
                    "status": "ok",
                    "data_dir": str(data_dir),
                    "today": data["today"],
                    "timezone": data["timezone"],
                    "applications": data["kpis"]["total_applications"],
                    "demo_mode": demo_mode,
                })
                return

            if path == "/api/dashboard":
                data = parse_dashboard_data(
                    data_dir,
                    weekend_days=weekend_days,
                    tz_name=tz_name,
                    demo_mode=demo_mode,
                )
                self._send_json(data)
                return

            self._serve_static(path)

    return CareerTrackerHandler


def _bind_server(
    host: str,
    preferred_port: int,
    handler_cls: type[BaseHTTPRequestHandler],
) -> tuple[ReusableThreadingHTTPServer, int]:
    ports = [preferred_port] + [p for p in range(PORT_SCAN_START, PORT_SCAN_END + 1) if p != preferred_port]
    last_err: OSError | None = None
    for port in ports:
        try:
            srv = ReusableThreadingHTTPServer((host, port), handler_cls)
            return srv, port
        except OSError as exc:
            last_err = exc
            if exc.errno in (errno.EADDRINUSE, 10048, 10013):
                continue
            raise
    raise RuntimeError(f"Could not bind any port in {preferred_port}/{PORT_SCAN_START}-{PORT_SCAN_END}: {last_err}")


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Career Tracker — local zero-dependency web dashboard")
    p.add_argument("--data-dir", type=Path, default=None, help="Directory containing tracker.csv (default: ./private)")
    p.add_argument("--demo", action="store_true", help="Serve sample data from ./examples/software_engineer")
    p.add_argument("--port", type=int, default=8090, help="Preferred port (auto-scans 8090..8110 if busy)")
    p.add_argument("--lan", action="store_true", help="Bind 0.0.0.0 for LAN & Smart TV (/?tv=1) access")
    p.add_argument("--no-open", action="store_true", help="Do not automatically open the browser")
    p.add_argument("--pid-file", type=Path, default=None, help="Write server PID to this file")
    p.add_argument("--stop", action="store_true", help="Stop a running server using --pid-file")
    p.add_argument("--check", action="store_true", help="Parse data directory once, print health JSON, and exit")
    p.add_argument("--weekend", type=str, default=None, help="Weekend days, e.g. 'sat,sun' (default) or 'fri,sat'")
    p.add_argument("--tz", type=str, default=None, help="Optional IANA timezone (default: local system timezone)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    demo_mode = bool(args.demo)
    if args.data_dir is not None:
        data_dir = args.data_dir.resolve()
    elif demo_mode:
        data_dir = DEMO_DATA_DIR.resolve()
    else:
        data_dir = DEFAULT_DATA_DIR.resolve()

    pid_file = args.pid_file or (data_dir / ".dashboard.pid")

    if args.stop:
        return _stop_via_pid_file(pid_file)

    weekend_days = parse_weekend_spec(args.weekend) if args.weekend else None

    if not args.check and not demo_mode and args.data_dir is None:
        _ensure_private_tracker(data_dir)

    if args.check:
        if not (data_dir / "tracker.csv").is_file():
            print(json.dumps({"status": "error", "error": f"Missing tracker.csv in {data_dir}"}))
            return 1
        data = parse_dashboard_data(
            data_dir,
            weekend_days=weekend_days,
            tz_name=args.tz,
            demo_mode=demo_mode,
        )
        summary = {
            "status": "ok",
            "data_dir": str(data_dir),
            "static_ready": (STATIC_DIR / "index.html").is_file(),
            "today": data["today"],
            "timezone": data["timezone"],
            "applications": data["kpis"]["total_applications"],
            "active_pipeline": data["kpis"]["active_pipeline"],
            "demo_mode": demo_mode,
        }
        print(json.dumps(summary, indent=2))
        return 0

    host = "0.0.0.0" if args.lan else "127.0.0.1"
    handler_cls = _make_handler(data_dir, STATIC_DIR, weekend_days, args.tz, demo_mode)
    server, actual_port = _bind_server(host, args.port, handler_cls)

    local_url = f"http://127.0.0.1:{actual_port}"
    print(f"Career Tracker running at {local_url}")
    print(f"Data directory: {data_dir}{' (demo mode)' if demo_mode else ''}")
    if args.lan:
        lan_ip = _detect_lan_ip()
        print(f"LAN URL:      http://{lan_ip}:{actual_port}")
        print(f"Smart TV URL: http://{lan_ip}:{actual_port}/?tv=1")

    if args.pid_file is not None:
        pid_file.parent.mkdir(parents=True, exist_ok=True)
        pid_file.write_text(str(os.getpid()), encoding="utf-8")

    if not args.no_open:
        threading.Timer(0.4, lambda: webbrowser.open(local_url)).start()

    def _shutdown(*_args: Any) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    try:
        signal.signal(signal.SIGTERM, _shutdown)
    except (ValueError, OSError):
        pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if args.pid_file is not None:
            try:
                pid_file.unlink(missing_ok=True)
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
