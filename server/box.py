"""Account, session and profile storage for the CFDG / Box local backend.

The Android client talks to this service over plain HTTP on port 19282.  The
wire contract implemented here was recovered from the client's embedded Lua
runner (libxlua.so section ``.cfdg_text``):

* POST /auth/box/login            {identifier, password}
* POST /auth/box/session/check    {openid?}  + Bearer token
* POST /auth/box/logout           {openid?}  + Bearer token
* GET  /local/profile                         + Bearer token

Only the Python standard library is required.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import threading
import time
from dataclasses import dataclass
from typing import Any


PBKDF2_ITERATIONS = 210_000
MAX_FIELD_BYTES = 64
LOGIN_WINDOW_SECONDS = 300
MAX_LOGIN_FAILURES = 6


class BoxError(Exception):
    """An error that maps directly onto a Box JSON error response."""

    def __init__(
        self,
        code: str,
        status: int = 400,
        message: str | None = None,
        *,
        retry_after_minutes: int | None = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.status = status
        self.message = message
        self.retry_after_minutes = retry_after_minutes

    def as_json(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"error": self.code}
        if self.message:
            payload["message"] = self.message
        if self.retry_after_minutes is not None:
            payload["retryAfterMinutes"] = self.retry_after_minutes
        return payload


def _now_ms() -> int:
    return int(time.time() * 1000)


def _hash_password(password: str, salt: bytes) -> str:
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return digest.hex()


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _valid_field(value: Any, *, allow_empty: bool = False) -> bool:
    if not isinstance(value, str):
        return False
    try:
        raw = value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return (allow_empty or len(raw) > 0) and len(raw) <= MAX_FIELD_BYTES


@dataclass
class Account:
    id: int
    username: str
    openid: str
    display_name: str
    disabled: bool


class BoxService:
    """SQLite-backed account and session service.

    By default the first login for an unknown account creates that account.
    This is convenient for a self-hosted test server; set
    ``auto_register=False`` and create users explicitly for a closed server.
    """

    def __init__(
        self,
        data_dir: str,
        *,
        auto_register: bool = True,
        token_ttl_days: int = 7,
        pbkdf2_iterations: int | None = None,
    ) -> None:
        self.data_dir = os.path.abspath(data_dir)
        os.makedirs(self.data_dir, exist_ok=True)
        self.db_path = os.path.join(self.data_dir, "box.sqlite3")
        self.auto_register = auto_register
        self.token_ttl_ms = int(token_ttl_days * 24 * 3600 * 1000)
        self._lock = threading.RLock()
        self._failures: dict[tuple[str, str], list[float]] = {}
        # Test hook: lower iteration count to keep unit tests fast.
        self._iterations = pbkdf2_iterations or PBKDF2_ITERATIONS
        self._init_db()

    # ------------------------------------------------------------------ db
    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 15000")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                PRAGMA journal_mode = WAL;
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    username_key TEXT NOT NULL UNIQUE,
                    openid TEXT NOT NULL UNIQUE,
                    display_name TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    disabled INTEGER NOT NULL DEFAULT 0,
                    created_at INTEGER NOT NULL,
                    last_login_at INTEGER
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
                    created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    revoked_at INTEGER,
                    last_seen_at INTEGER
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_account
                    ON sessions(account_id);
                """
            )
            conn.commit()

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _normalise_identifier(identifier: Any) -> str:
        if not _valid_field(identifier):
            raise BoxError(
                "VALIDATION_ERROR",
                400,
                "Please enter an account of 1-64 bytes.",
            )
        value = identifier.strip()
        if not _valid_field(value):
            raise BoxError(
                "VALIDATION_ERROR",
                400,
                "Please enter an account of 1-64 bytes.",
            )
        return value

    @staticmethod
    def _normalise_password(password: Any) -> str:
        if not _valid_field(password):
            raise BoxError(
                "VALIDATION_ERROR",
                400,
                "Please enter a password of 1-64 bytes.",
            )
        return password

    @staticmethod
    def _account_from_row(row: sqlite3.Row) -> Account:
        return Account(
            id=int(row["id"]),
            username=str(row["username"]),
            openid=str(row["openid"]),
            display_name=str(row["display_name"]),
            disabled=bool(row["disabled"]),
        )

    def _rate_key(self, client_ip: str, username: str) -> tuple[str, str]:
        return (client_ip or "unknown", username.casefold())

    def _check_rate_limit(self, key: tuple[str, str]) -> None:
        now = time.monotonic()
        attempts = self._failures.get(key, [])
        attempts = [t for t in attempts if now - t < LOGIN_WINDOW_SECONDS]
        self._failures[key] = attempts
        if len(attempts) >= MAX_LOGIN_FAILURES:
            wait = LOGIN_WINDOW_SECONDS - (now - attempts[0])
            minutes = max(1, int((wait + 59) // 60))
            raise BoxError(
                "RATE_LIMITED",
                429,
                "Too many attempts. Please try again later.",
                retry_after_minutes=minutes,
            )

    def _record_failure(self, key: tuple[str, str]) -> None:
        now = time.monotonic()
        self._failures.setdefault(key, []).append(now)

    def _new_session(self, conn: sqlite3.Connection, account_id: int) -> tuple[str, int]:
        token = secrets.token_urlsafe(32)
        now = _now_ms()
        expires_at = now + self.token_ttl_ms
        conn.execute(
            "INSERT INTO sessions(token_hash, account_id, created_at, expires_at) "
            "VALUES (?, ?, ?, ?)",
            (_token_hash(token), account_id, now, expires_at),
        )
        return token, expires_at

    # --------------------------------------------------------------- public
    def create_user(
        self,
        identifier: str,
        password: str,
        *,
        display_name: str | None = None,
        replace: bool = False,
    ) -> Account:
        """Create (or optionally reset) an account from an admin CLI."""
        name = self._normalise_identifier(identifier)
        pwd = self._normalise_password(password)
        shown = (display_name or name).strip() or name
        if len(shown.encode("utf-8")) > MAX_FIELD_BYTES:
            raise BoxError("VALIDATION_ERROR", 400, "Display name too long.")
        key = name.casefold()
        salt = os.urandom(16)
        password_hash = _hash_password(pwd, salt)
        now = _now_ms()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM accounts WHERE username_key = ?", (key,)
            ).fetchone()
            if row is not None:
                if not replace:
                    raise BoxError("ACCOUNT_EXISTS", 409, "Account already exists.")
                conn.execute(
                    "UPDATE accounts SET username=?, display_name=?, salt=?, "
                    "password_hash=?, disabled=0 WHERE id=?",
                    (name, shown, salt.hex(), password_hash, row["id"]),
                )
                conn.execute(
                    "UPDATE sessions SET revoked_at=? WHERE account_id=? AND revoked_at IS NULL",
                    (now, row["id"]),
                )
                conn.commit()
                account_id = int(row["id"])
            else:
                openid = "cfdg_" + secrets.token_hex(12)
                cur = conn.execute(
                    "INSERT INTO accounts(username, username_key, openid, display_name, "
                    "salt, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (name, key, openid, shown, salt.hex(), password_hash, now),
                )
                conn.commit()
                account_id = int(cur.lastrowid)
            row = conn.execute(
                "SELECT * FROM accounts WHERE id=?", (account_id,)
            ).fetchone()
        return self._account_from_row(row)

    def list_users(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT username, openid, display_name, disabled, created_at, "
                "last_login_at FROM accounts ORDER BY id"
            ).fetchall()
        return [dict(row) for row in rows]

    def login(self, identifier: Any, password: Any, client_ip: str = "") -> dict[str, Any]:
        name = self._normalise_identifier(identifier)
        pwd = self._normalise_password(password)
        key = self._rate_key(client_ip, name)
        now = _now_ms()
        with self._lock:
            self._check_rate_limit(key)
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT * FROM accounts WHERE username_key = ?", (name.casefold(),)
                ).fetchone()
                if row is None:
                    if not self.auto_register:
                        self._record_failure(key)
                        raise BoxError(
                            "INVALID_CREDENTIALS",
                            401,
                            "Invalid account or password.",
                        )
                    salt = os.urandom(16)
                    password_hash = _hash_password(pwd, salt)
                    openid = "cfdg_" + secrets.token_hex(12)
                    try:
                        conn.execute(
                            "INSERT INTO accounts(username, username_key, openid, display_name, "
                            "salt, password_hash, created_at, last_login_at) "
                            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (
                                name,
                                name.casefold(),
                                openid,
                                name,
                                salt.hex(),
                                password_hash,
                                now,
                                now,
                            ),
                        )
                        conn.commit()
                    except sqlite3.IntegrityError:
                        conn.rollback()
                        row = conn.execute(
                            "SELECT * FROM accounts WHERE username_key = ?",
                            (name.casefold(),),
                        ).fetchone()
                        if row is None:
                            raise
                    else:
                        row = conn.execute(
                            "SELECT * FROM accounts WHERE username_key = ?",
                            (name.casefold(),),
                        ).fetchone()
                if row is not None:
                    if row["disabled"]:
                        self._record_failure(key)
                        raise BoxError("ACCOUNT_DISABLED", 403, "This account is disabled.")
                    candidate = _hash_password(pwd, bytes.fromhex(row["salt"]))
                    if not hmac.compare_digest(candidate, str(row["password_hash"])):
                        self._record_failure(key)
                        raise BoxError(
                            "INVALID_CREDENTIALS",
                            401,
                            "Invalid account or password.",
                        )
                account = self._account_from_row(row)
                token, expires_at = self._new_session(conn, account.id)
                conn.execute(
                    "UPDATE accounts SET last_login_at=? WHERE id=?",
                    (now, account.id),
                )
                conn.commit()
            self._failures.pop(key, None)
        return {
            "openid": account.openid,
            "token": token,
            "expiresAt": expires_at,
            "displayName": account.display_name,
        }

    def _resolve_token(
        self, conn: sqlite3.Connection, token: Any
    ) -> tuple[sqlite3.Row, Account]:
        if not isinstance(token, str) or not token or len(token) > 512:
            raise BoxError("INVALID_SESSION", 401, "Session is missing or invalid.")
        digest = _token_hash(token)
        row = conn.execute(
            "SELECT s.*, a.username, a.openid AS account_openid, a.display_name, "
            "a.disabled FROM sessions s JOIN accounts a ON a.id = s.account_id "
            "WHERE s.token_hash = ?",
            (digest,),
        ).fetchone()
        now = _now_ms()
        if (
            row is None
            or row["revoked_at"] is not None
            or int(row["expires_at"]) <= now
            or row["disabled"]
        ):
            raise BoxError("INVALID_SESSION", 401, "Session is missing or expired.")
        account = Account(
            id=int(row["account_id"]),
            username=str(row["username"]),
            openid=str(row["account_openid"]),
            display_name=str(row["display_name"]),
            disabled=bool(row["disabled"]),
        )
        return row, account

    def check_session(
        self, token: Any, openid: Any = None, client_ip: str = ""
    ) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            row, account = self._resolve_token(conn, token)
            if openid not in (None, "") and str(openid) != account.openid:
                raise BoxError("INVALID_SESSION", 401, "Session identity mismatch.")
            now = _now_ms()
            conn.execute(
                "UPDATE sessions SET last_seen_at=? WHERE token_hash=?",
                (now, row["token_hash"]),
            )
            conn.commit()
            return {"valid": True, "expiresAt": int(row["expires_at"])}

    def logout(self, token: Any, openid: Any = None) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            row, account = self._resolve_token(conn, token)
            if openid not in (None, "") and str(openid) != account.openid:
                raise BoxError("INVALID_SESSION", 401, "Session identity mismatch.")
            now = _now_ms()
            conn.execute(
                "UPDATE sessions SET revoked_at=? WHERE token_hash=?",
                (now, row["token_hash"]),
            )
            conn.commit()
        return {"ok": True}

    def profile(self, token: Any, openid: Any = None) -> dict[str, Any]:
        with self._lock, self._connect() as conn:
            row, account = self._resolve_token(conn, token)
            if openid not in (None, "") and str(openid) != account.openid:
                raise BoxError("INVALID_SESSION", 401, "Session identity mismatch.")
            account_row = conn.execute(
                "SELECT created_at, last_login_at FROM accounts WHERE id=?",
                (account.id,),
            ).fetchone()
        return {
            "openid": account.openid,
            "displayName": account.display_name,
            "account": account.username,
            "createdAt": int(account_row["created_at"]),
            "lastLoginAt": int(account_row["last_login_at"] or 0),
            "serverTime": _now_ms(),
            "mode": "local",
            "payments": False,
        }

    def purge_expired_sessions(self) -> int:
        cutoff = _now_ms() - 24 * 3600 * 1000
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM sessions WHERE expires_at < ? OR revoked_at IS NOT NULL",
                (cutoff,),
            )
            conn.commit()
            return cur.rowcount
