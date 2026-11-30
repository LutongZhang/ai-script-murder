from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from uuid import uuid4


class AccountError(Exception):
    def __init__(self, message: str, status: int = 400, code: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.code = code


SESSION_SECONDS = 30 * 24 * 60 * 60
COOKIE_NAME = "npc_session"


class AccountStore:
    """Local accounts, revocable sessions and per-account game checkpoints."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.lock = RLock()
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock, self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY, username TEXT NOT NULL,
                    username_key TEXT NOT NULL UNIQUE,
                    salt BLOB NOT NULL, password_hash BLOB NOT NULL,
                    is_guest INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL,
                    expires_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS games (
                    user_id TEXT NOT NULL, script_id TEXT NOT NULL,
                    checkpoint TEXT NOT NULL,
                    PRIMARY KEY (user_id, script_id)
                );
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
            if "is_guest" not in columns:
                db.execute("ALTER TABLE users ADD COLUMN is_guest INTEGER NOT NULL DEFAULT 0")
        os.chmod(path, 0o600)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def credentials(username: str, password: str) -> tuple[str, str]:
        username = username.strip()
        if not re.fullmatch(r"[A-Za-z0-9_]{3,24}", username):
            raise AccountError("用户名须为 3–24 位字母、数字或下划线。")
        if not 8 <= len(password) <= 128:
            raise AccountError("密码须为 8–128 个字符。")
        return username, username.casefold()

    @staticmethod
    def password_hash(password: str, salt: bytes) -> bytes:
        return hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)

    @staticmethod
    def token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def register(self, username: str, password: str, guest_id: str | None = None) -> tuple[dict, str]:
        username, key = self.credentials(username, password)
        salt = secrets.token_bytes(16)
        password_hash = self.password_hash(password, salt)
        user = {"id": guest_id or str(uuid4()), "username": username, "isGuest": False}
        try:
            with self.lock, self.connect() as db:
                if guest_id:
                    updated = db.execute("""
                        UPDATE users SET username = ?, username_key = ?, salt = ?, password_hash = ?, is_guest = 0
                        WHERE id = ? AND is_guest = 1
                    """, (username, key, salt, password_hash, guest_id))
                    if updated.rowcount != 1:
                        raise AccountError("游客身份已经变化，请刷新后再注册。", 409, "ACCOUNT_CHANGED")
                    # A guest credential must not grant access to the upgraded account.
                    db.execute("DELETE FROM sessions WHERE user_id = ?", (guest_id,))
                else:
                    db.execute("INSERT INTO users (id, username, username_key, salt, password_hash) VALUES (?, ?, ?, ?, ?)",
                               (user["id"], username, key, salt, password_hash))
                token = self.new_session(db, user["id"])
        except sqlite3.IntegrityError as exc:
            raise AccountError("这个用户名已经注册，请登录或换一个用户名。", 409) from exc
        return user, token

    def guest(self) -> tuple[dict, str]:
        user = {"id": str(uuid4()), "username": "游客", "isGuest": True}
        with self.lock, self.connect() as db:
            db.execute("INSERT INTO users (id, username, username_key, salt, password_hash, is_guest) VALUES (?, ?, ?, ?, ?, 1)",
                       (user["id"], user["username"], f"guest:{user['id']}", b"", b""))
            token = self.new_session(db, user["id"])
        return user, token

    def login(self, username: str, password: str) -> tuple[dict, str]:
        _, key = self.credentials(username, password)
        with self.lock, self.connect() as db:
            row = db.execute("SELECT * FROM users WHERE username_key = ? AND is_guest = 0", (key,)).fetchone()
        # Do the same derivation for an unknown username.
        calculated = self.password_hash(password, row["salt"] if row else bytes(16))
        if row is None or not hmac.compare_digest(calculated, row["password_hash"]):
            raise AccountError("用户名或密码不正确。", 401)
        with self.lock, self.connect() as db:
            token = self.new_session(db, row["id"])
        return {"id": row["id"], "username": row["username"], "isGuest": False}, token

    def new_session(self, db: sqlite3.Connection, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expires_at <= ?", (time.time(),))
        db.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                   (self.token_hash(token), user_id, time.time() + SESSION_SECONDS))
        return token

    def user(self, token: str) -> dict | None:
        if not token or len(token) > 128:
            return None
        with self.lock, self.connect() as db:
            row = db.execute("""
                SELECT users.id, users.username, users.is_guest FROM sessions
                JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = ? AND sessions.expires_at > ?
            """, (self.token_hash(token), time.time())).fetchone()
        return {"id": row["id"], "username": row["username"], "isGuest": bool(row["is_guest"])} if row else None

    def logout(self, token: str) -> None:
        with self.lock, self.connect() as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (self.token_hash(token),))

    def load_game(self, user_id: str, script_id: str) -> dict | None:
        with self.lock, self.connect() as db:
            row = db.execute("SELECT checkpoint FROM games WHERE user_id = ? AND script_id = ?",
                             (user_id, script_id)).fetchone()
        return json.loads(row["checkpoint"]) if row else None

    def save_game(self, user_id: str, script_id: str, checkpoint: dict) -> None:
        with self.lock, self.connect() as db:
            db.execute("""INSERT INTO games VALUES (?, ?, ?)
                          ON CONFLICT(user_id, script_id) DO UPDATE SET checkpoint = excluded.checkpoint""",
                       (user_id, script_id, json.dumps(checkpoint, ensure_ascii=False)))
