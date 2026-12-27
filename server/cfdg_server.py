#!/usr/bin/env python3
"""CFDG local backend: Box accounts (HTTP 19282) + game endpoint (TCP 12101).

Run ``python cfdg_server.py`` from this directory.  See README.md.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import logging.handlers
import mimetypes
import os
import signal
import sys
import threading
import time
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from box import BoxError, BoxService
from game import GameServer


ROOT = Path(__file__).resolve().parent
BAKED_VERSION = "1.28.0.10090"
BAKED_STORY_ID = 1004
MAX_REQUEST_BYTES = 16 * 1024
log = logging.getLogger("cfdg")


@dataclass
class ServerConfig:
    host: str = "127.0.0.1"
    http_port: int = 19282
    game_port: int = 12101
    data_dir: str = str(ROOT / "data")
    capture_dir: str = str(ROOT / "logs" / "captures")
    cdn_dir: str | None = None
    advertise_host: str | None = None
    advertise_port: int | None = None
    auto_register: bool = True
    token_ttl_days: int = 7
    log_dir: str = str(ROOT / "logs")
    log_level: str = "INFO"
    cdn_pointer: bool = True


class CfdgHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], app: "CfdgApp") -> None:
        self.app = app
        super().__init__(address, CfdgRequestHandler)


class CfdgRequestHandler(BaseHTTPRequestHandler):
    server_version = "CFDGLocal/1.0"
    protocol_version = "HTTP/1.1"

    @property
    def app(self) -> "CfdgApp":
        return self.server.app  # type: ignore[attr-defined]

    # ------------------------------------------------------------ plumbing
    def log_message(self, fmt: str, *args: Any) -> None:
        # Keep the default access log out of stderr; write a compact line to
        # our own logger so tokens/paths stay out of noisy output.
        log.info("%s %s", self.address_string(), fmt % args)

    def _send_json(
        self, status: int, payload: dict[str, Any], *, extra_headers: dict[str, str] | None = None
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if extra_headers:
            for key, value in extra_headers.items():
                self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_error(self, error: BoxError) -> None:
        self._send_json(error.status, error.as_json())

    def _bearer(self) -> str | None:
        value = self.headers.get("Authorization", "")
        if value.lower().startswith("bearer "):
            token = value[7:].strip()
            return token or None
        return None

    def _read_json(self) -> dict[str, Any]:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            return {}
        try:
            length = int(raw_length)
        except ValueError:
            raise BoxError("VALIDATION_ERROR", 400, "Invalid Content-Length.")
        if length < 0 or length > MAX_REQUEST_BYTES:
            raise BoxError("VALIDATION_ERROR", 413, "Request body too large.")
        raw = self.rfile.read(length) if length else b""
        if not raw:
            return {}
        try:
            value = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise BoxError("VALIDATION_ERROR", 400, "Body must be a JSON object.")
        if not isinstance(value, dict):
            raise BoxError("VALIDATION_ERROR", 400, "Body must be a JSON object.")
        return value

    def _client_ip(self) -> str:
        return self.client_address[0] if self.client_address else ""

    # ------------------------------------------------------------ GET / HEAD
    def do_GET(self) -> None:
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        try:
            if path == "/healthz":
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "service": "cfdg-local",
                        "version": 1,
                        "httpPort": self.app.config.http_port,
                        "gamePort": self.app.config.game_port,
                        "time": int(time.time() * 1000),
                    },
                )
                return
            if path == "/local/profile":
                token = self._bearer()
                if not token:
                    raise BoxError("INVALID_SESSION", 401, "Missing bearer token.")
                profile = self.app.box.profile(token)
                self._send_json(200, profile)
                return
            if path.startswith("/cfdg/"):
                self._serve_cdn(path[len("/cfdg/") :])
                return
            self._send_json(404, {"error": "NOT_FOUND"})
        except BoxError as exc:
            self._send_error(exc)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            log.exception("GET %s failed", path)
            self._safe_internal_error()

    def do_HEAD(self) -> None:
        self.do_GET()

    def _serve_cdn(self, relative: str) -> None:
        # A self-hosted install must not need the original author's CDN.  The
        # APK already embeds the 2.1 GB *base* resource tree, while the
        # author's served manifest additionally lists 14,922 on-demand Puffer
        # files (4.78 GB).  We therefore publish a small manifest that matches
        # the embedded base exactly (no downloads) and an empty image map, so
        # the stock resource manager uses the base assets at their original
        # paths.  Operators who want the optional Puffer files can put a full
        # mirror under --cdn-dir; those files take precedence below.
        relative = relative.lstrip("/")
        cdn_root: Path | None = None
        target: Path | None = None
        if self.app.config.cdn_dir:
            cdn_root = Path(self.app.config.cdn_dir).resolve()
            target = (cdn_root / relative).resolve()
            try:
                target.relative_to(cdn_root)
            except ValueError:
                target = None
        if target is not None and target.is_file():
            stat = target.stat()
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(stat.st_size))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command != "HEAD":
                with target.open("rb") as fh:
                    while True:
                        chunk = fh.read(256 * 1024)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
            return
        if not self.app.config.cdn_pointer:
            self._send_json(404, {"error": "CDN_POINTER_DISABLED"})
            return
        rel = relative.rstrip("/")
        bundle = self.app.base_cdn
        if rel == "bootstrap/latest.json":
            self._send_json(200, bundle["pointer"])
            return
        if rel == bundle["manifest_path"] or rel == bundle["image_map_path"]:
            body = bundle["manifest"] if rel == bundle["manifest_path"] else bundle["image_map"]
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        self._send_json(404, {"error": "NOT_FOUND"})

    # ----------------------------------------------------------------- POST
    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        try:
            body = self._read_json()
            if path == "/auth/box/login":
                result = self.app.box.login(
                    body.get("identifier"), body.get("password"), self._client_ip()
                )
                if self.app.config.advertise_host:
                    result["host"] = self.app.config.advertise_host
                    result["port"] = (
                        self.app.config.advertise_port or self.app.config.game_port
                    )
                log.info("box login ok openid=%s", result.get("openid"))
                self._send_json(200, result)
                return
            if path == "/auth/box/session/check":
                token = self._bearer()
                if not token:
                    raise BoxError("INVALID_SESSION", 401, "Missing bearer token.")
                result = self.app.box.check_session(
                    token, body.get("openid"), self._client_ip()
                )
                self._send_json(200, result)
                return
            if path == "/auth/box/logout":
                token = self._bearer()
                if not token:
                    raise BoxError("INVALID_SESSION", 401, "Missing bearer token.")
                result = self.app.box.logout(token, body.get("openid"))
                log.info("box logout ok")
                self._send_json(200, result)
                return
            self._send_json(404, {"error": "NOT_FOUND"})
        except BoxError as exc:
            if exc.code == "INVALID_CREDENTIALS":
                log.warning("box login rejected from %s", self._client_ip())
            self._send_error(exc)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            log.exception("POST %s failed", path)
            self._safe_internal_error()

    def _safe_internal_error(self) -> None:
        try:
            self._send_json(500, {"error": "INTERNAL_ERROR"})
        except Exception:
            pass


class CfdgApp:
    def __init__(self, config: ServerConfig, box: BoxService) -> None:
        self.config = config
        self.box = box
        # Base-only resource manifest: the APK embeds the base tree, so this
        # makes the client's bootstrap pass with zero network file downloads.
        manifest = {
            "version": BAKED_VERSION,
            "storyId": BAKED_STORY_ID,
            "layout": "docResDir",
            "source": "cfdg-local-base-only",
            "files": [],
            "packs": [],
        }
        manifest_bytes = json.dumps(
            manifest, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
        manifest_md5 = hashlib.md5(manifest_bytes).hexdigest()
        image_map_bytes = b"{}"
        image_map_md5 = hashlib.md5(image_map_bytes).hexdigest()
        prefix = f"bootstrap/{BAKED_VERSION}/"
        self.base_cdn = {
            "manifest": manifest_bytes,
            "image_map": image_map_bytes,
            "manifest_md5": manifest_md5,
            "image_map_md5": image_map_md5,
            "manifest_path": prefix + f"manifest-{manifest_md5}.json",
            "image_map_path": prefix + f"image-map-{image_map_md5}.json",
            "pointer": {
                "schema": 1,
                "seq": 1,
                "version": BAKED_VERSION,
                "manifest": manifest_md5,
                "imageMap": image_map_md5,
            },
        }


def configure_logging(log_dir: str, level: str) -> None:
    os.makedirs(log_dir, exist_ok=True)
    numeric = getattr(logging, level.upper(), logging.INFO)
    root = logging.getLogger()
    root.setLevel(numeric)
    root.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    root.addHandler(console)
    file_handler = logging.handlers.RotatingFileHandler(
        os.path.join(log_dir, "server.log"),
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    root.addHandler(file_handler)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CFDG / 重返帝国 local backend (Box accounts + game endpoint)"
    )
    parser.add_argument("--host", default=os.environ.get("CFDG_HOST", "127.0.0.1"))
    parser.add_argument(
        "--http-port", type=int, default=int(os.environ.get("CFDG_HTTP_PORT", "19282"))
    )
    parser.add_argument(
        "--game-port", type=int, default=int(os.environ.get("CFDG_GAME_PORT", "12101"))
    )
    parser.add_argument("--data-dir", default=os.environ.get("CFDG_DATA_DIR", str(ROOT / "data")))
    parser.add_argument("--log-dir", default=os.environ.get("CFDG_LOG_DIR", str(ROOT / "logs")))
    parser.add_argument("--cdn-dir", default=os.environ.get("CFDG_CDN_DIR"))
    parser.add_argument("--no-cdn-pointer", action="store_true")
    parser.add_argument("--advertise-host", default=os.environ.get("CFDG_ADVERTISE_HOST"))
    parser.add_argument("--advertise-port", type=int, default=None)
    parser.add_argument(
        "--no-auto-register",
        action="store_true",
        help="Reject unknown accounts instead of creating them on first login.",
    )
    parser.add_argument("--token-ttl-days", type=int, default=7)
    parser.add_argument("--log-level", default=os.environ.get("CFDG_LOG_LEVEL", "INFO"))
    parser.add_argument("--create-user", metavar="USER", help="Create an account and exit")
    parser.add_argument("--password", metavar="PASSWORD", help="Password for --create-user")
    parser.add_argument("--reset-password", action="store_true")
    parser.add_argument("--list-users", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = ServerConfig(
        host=args.host,
        http_port=args.http_port,
        game_port=args.game_port,
        data_dir=args.data_dir,
        capture_dir=str(Path(args.log_dir) / "captures"),
        cdn_dir=args.cdn_dir,
        advertise_host=args.advertise_host,
        advertise_port=args.advertise_port,
        auto_register=not args.no_auto_register,
        token_ttl_days=args.token_ttl_days,
        log_dir=args.log_dir,
        log_level=args.log_level,
        cdn_pointer=not args.no_cdn_pointer,
    )
    configure_logging(config.log_dir, config.log_level)
    box = BoxService(
        config.data_dir,
        auto_register=config.auto_register,
        token_ttl_days=config.token_ttl_days,
    )
    if args.list_users:
        for user in box.list_users():
            state = "disabled" if user["disabled"] else "active"
            print(f"{user['username']}\t{user['openid']}\t{user['display_name']}\t{state}")
        return 0
    if args.create_user:
        if not args.password:
            import getpass

            password = getpass.getpass("Password: ")
            confirm = getpass.getpass("Repeat password: ")
            if password != confirm:
                print("Passwords do not match.", file=sys.stderr)
                return 2
        else:
            password = args.password
        try:
            account = box.create_user(
                args.create_user, password, replace=args.reset_password
            )
        except BoxError as exc:
            print(f"Error: {exc.code}: {exc.message or ''}", file=sys.stderr)
            return 1
        print(f"Account ready: {account.username} (openid={account.openid})")
        return 0

    app = CfdgApp(config, box)
    httpd = CfdgHTTPServer((config.host, config.http_port), app)
    game = GameServer(
        config.host,
        config.game_port,
        config.capture_dir,
        advertise_host=config.advertise_host,
        advertise_port=config.advertise_port,
        data_dir=config.data_dir,
    )
    log.info(
        "CFDG local backend starting: HTTP=%s:%d game=%s:%d data=%s",
        config.host,
        config.http_port,
        config.host,
        config.game_port,
        config.data_dir,
    )
    if config.host in ("0.0.0.0", "::"):
        log.warning("Listening on all interfaces: Box login uses plain HTTP (test server only).")
    http_thread = threading.Thread(target=httpd.serve_forever, name="http", daemon=True)
    http_thread.start()
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def runner() -> None:
        await game.start()
        stop = asyncio.Event()

        def request_stop(*_: Any) -> None:
            stop.set()

        for sig_name in ("SIGINT", "SIGTERM"):
            maybe = getattr(signal, sig_name, None)
            if maybe is not None:
                try:
                    loop.add_signal_handler(maybe, request_stop)
                except (NotImplementedError, RuntimeError):
                    pass
        try:
            await stop.wait()
        except KeyboardInterrupt:
            pass
        finally:
            await game.stop()

    try:
        loop.run_until_complete(runner())
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
        httpd.server_close()
        http_thread.join(timeout=3)
        loop.close()
        log.info("CFDG local backend stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
