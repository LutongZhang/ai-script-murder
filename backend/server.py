from __future__ import annotations

import json
import mimetypes
import os
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from threading import RLock
from urllib.parse import parse_qs, urlsplit

if __package__:
    from .game import Game, GameError
    from .npc_ai import AIError, generate_reply, start_ai, stop_ai, ai_status
    from .scripts import DEFAULT_SCRIPT_ID, load_scripts, script_summary
    from .accounts import AccountError, AccountStore, COOKIE_NAME, SESSION_SECONDS
else:
    from game import Game, GameError
    from npc_ai import AIError, generate_reply, start_ai, stop_ai, ai_status
    from scripts import DEFAULT_SCRIPT_ID, load_scripts, script_summary
    from accounts import AccountError, AccountStore, COOKIE_NAME, SESSION_SECONDS

BASE_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = BASE_DIR / "frontend" / "dist"
SCRIPTS = load_scripts()
GAMES = {script_id: Game(script, generate_reply) for script_id, script in SCRIPTS.items()}
# Keep the original default-script entry points usable for local integrations.
CASE_DATA = SCRIPTS[DEFAULT_SCRIPT_ID]
GAME = GAMES[DEFAULT_SCRIPT_ID]
ACCOUNTS = AccountStore(Path(os.getenv("NPC_DATA_DIR", str(BASE_DIR / "backend" / "runtime"))) / "accounts.sqlite3")
USER_GAMES: dict[tuple[str, str], Game] = {}
USER_GAMES_LOCK = RLock()


def get_game(script_id: Any = DEFAULT_SCRIPT_ID, user_id: str | None = None) -> Game:
    if not isinstance(script_id, str):
        raise GameError("scriptId 必须是字符串。", 400)
    if script_id not in GAMES:
        raise GameError("这个剧本不存在，请返回剧本库重新选择。", 404)
    if user_id is None:
        return GAMES[script_id]
    key = (user_id, script_id)
    with USER_GAMES_LOCK:
        if key not in USER_GAMES:
            game = Game(SCRIPTS[script_id], generate_reply)
            game.owner_id = user_id
            saved = ACCOUNTS.load_game(user_id, script_id)
            if saved:
                try:
                    game.restore_checkpoint(saved)
                except GameError as exc:
                    raise GameError("这个剧本的旧存档与当前版本不兼容，请联系服务管理员处理。") from exc
            USER_GAMES[key] = game
        return USER_GAMES[key]


def script_catalog(user_id: str) -> dict[str, Any]:
    return {
        "defaultScriptId": DEFAULT_SCRIPT_ID,
        "scripts": [
            {**script_summary(script), "progress": {
                "started": bool(state["player"]), "phase": state["phase"],
                "phaseLabel": state["phaseLabel"],
                "playerName": state["player"]["name"] if state["player"] else None,
            }}
            for script_id, script in SCRIPTS.items()
            for state in [get_game(script_id, user_id).state()]
        ],
    }


class RequestHandler(BaseHTTPRequestHandler):
    def _write_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK,
                    cookie: str | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def _write_file(self, file_path: Path) -> None:
        content = file_path.read_bytes()
        content_type, _ = mimetypes.guess_type(str(file_path))
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _serve_frontend(self, request_path: str) -> None:
        if not DIST_DIR.exists():
            self._write_json({"error": "前端尚未构建，请执行 npm --prefix frontend run build。"},
                             HTTPStatus.SERVICE_UNAVAILABLE)
            return
        relative_path = request_path.lstrip("/") or "index.html"
        candidate = (DIST_DIR / relative_path).resolve()
        if DIST_DIR.resolve() not in candidate.parents and candidate != DIST_DIR.resolve():
            self._write_json({"error": "Invalid path"}, HTTPStatus.BAD_REQUEST)
            return
        self._write_file(candidate if candidate.is_file() else DIST_DIR / "index.html")

    def do_OPTIONS(self) -> None:
        self._write_json({"ok": True})

    def _token(self) -> str:
        cookie = SimpleCookie()
        try:
            cookie.load(self.headers.get("Cookie", ""))
        except CookieError:
            return ""
        return cookie[COOKIE_NAME].value if COOKIE_NAME in cookie else ""

    def _user(self) -> dict:
        user = ACCOUNTS.user(self._token())
        if not user:
            raise AccountError("请先登录后再进入剧本。", 401, "LOGIN_REQUIRED")
        expected = self.headers.get("X-Player-Id")
        if expected and expected != user["id"]:
            raise AccountError("当前浏览器的账号已经切换，请重新打开游戏。", 409, "ACCOUNT_CHANGED")
        return user

    def _session_cookie(self, token: str) -> str:
        secure = "; Secure" if os.getenv("NPC_SECURE_COOKIE") == "1" else ""
        return (f"{COOKIE_NAME}={token}; Path=/; HttpOnly; SameSite=Lax; "
                f"Max-Age={SESSION_SECONDS if token else 0}{secure}")

    def _same_origin(self) -> None:
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).netloc != self.headers.get("Host"):
            raise AccountError("请从本站页面提交请求。", 403)
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            raise AccountError("请从本站页面提交请求。", 403)

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        try:
            if url.path == "/api/auth/me":
                self._write_json({"user": ACCOUNTS.user(self._token())})
            elif url.path == "/api/ai-status":
                self._user()
                self._write_json(ai_status())
            elif url.path == "/api/scripts":
                self._write_json(script_catalog(self._user()["id"]))
            elif url.path == "/api/state":
                query = parse_qs(url.query)
                script_id = query.get("scriptId", [DEFAULT_SCRIPT_ID])[0]
                self._write_json(get_game(script_id, self._user()["id"]).state())
            elif url.path.startswith("/api/"):
                self._write_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
            else:
                self._serve_frontend(url.path)
        except (AccountError, GameError) as exc:
            self._write_json({"error": str(exc), "code": getattr(exc, "code", "")}, exc.status)

    def do_POST(self) -> None:
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= content_length <= 65536:
                raise ValueError("Invalid content length")
            raw_body = self.rfile.read(content_length) if content_length else b"{}"
            payload = json.loads(raw_body.decode("utf-8"))
        except (ValueError, UnicodeError):
            self._write_json({"error": "请求必须是有效 JSON，且不超过 64 KB。"}, HTTPStatus.BAD_REQUEST)
            return
        if not isinstance(payload, dict):
            self._write_json({"error": "请求 JSON 必须是对象。"}, HTTPStatus.BAD_REQUEST)
            return

        def text_field(name: str, default: str | None = None) -> str:
            value = payload.get(name, default)
            if not isinstance(value, str):
                raise GameError(f"{name} 必须是字符串。", 400)
            return value

        try:
            self._same_origin()
            path = urlsplit(self.path).path
            if path == "/api/auth/guest":
                current = self._user() if self.headers.get("X-Player-Id") else ACCOUNTS.user(self._token())
                if current:
                    if not current["isGuest"]:
                        raise AccountError("当前已登录正式账号，继续使用即可。", 409, "ACCOUNT_CHANGED")
                    self._write_json({"user": current})
                else:
                    user, token = ACCOUNTS.guest()
                    self._write_json({"user": user}, cookie=self._session_cookie(token))
                return
            if path in {"/api/auth/register", "/api/auth/login"}:
                current = self._user() if self.headers.get("X-Player-Id") else ACCOUNTS.user(self._token())
                if path.endswith("register"):
                    user, token = ACCOUNTS.register(text_field("username"), text_field("password"),
                                                    current["id"] if current and current["isGuest"] else None)
                else:
                    user, token = ACCOUNTS.login(text_field("username"), text_field("password"))
                ACCOUNTS.logout(self._token())
                self._write_json({"user": user}, cookie=self._session_cookie(token))
                return
            if path == "/api/auth/logout":
                self._user()
                ACCOUNTS.logout(self._token())
                self._write_json({"ok": True}, cookie=self._session_cookie(""))
                return
            user = self._user()
            game = get_game(payload.get("scriptId", DEFAULT_SCRIPT_ID), user["id"])
            if path == "/api/reset":
                response = game.reset()
            elif path == "/api/start":
                response = game.start(text_field("roleId"))
            elif path == "/api/start-killer":
                response = game.start(mode="killer", variant=text_field("variant", "challenge"))
            elif path == "/api/prepare":
                response = game.prepare(text_field("optionId"))
            elif path == "/api/advance":
                response = game.advance(confirm_accusation=payload.get("confirmAccusation") is True,
                                        final_statement=text_field("finalStatement", ""))
            elif path == "/api/search":
                response = game.search(text_field("locationId"))
            elif path == "/api/publish":
                response = game.publish(text_field("evidenceId"))
            elif path == "/api/question":
                response = game.private(text_field("npcId"), text_field("question"))
            elif path == "/api/initiative":
                response = game.initiative()
            elif path == "/api/invitation-response":
                response = game.respond_invitation(text_field("invitationId"), text_field("decision"))
            elif path == "/api/discuss":
                response = game.discuss(text_field("message", ""))
            elif path == "/api/ai-turn":
                response = game.ai_turn()
            elif path == "/api/vote":
                response = game.vote(text_field("targetId"))
            else:
                self._write_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)
                return
        except (AccountError, AIError, GameError) as exc:
            if "game" in locals():
                with game.lock:
                    ACCOUNTS.save_game(user["id"], game.source_case["id"], game.checkpoint())
            self._write_json({"error": str(exc), "code": getattr(exc, "code", "")}, exc.status)
            return
        with game.lock:
            ACCOUNTS.save_game(user["id"], game.source_case["id"], game.checkpoint())
        self._write_json(response)

    def log_message(self, format: str, *args: Any) -> None:
        return


def main() -> None:
    host = os.getenv("NPC_HOST", "127.0.0.1")
    port = int(os.getenv("NPC_PORT", "8000"))
    server = ThreadingHTTPServer((host, port), RequestHandler)
    try:
        start_ai()
        print(f"AI service: {json.dumps(ai_status(), ensure_ascii=False)}")
    except AIError as exc:
        print(f"AI service unavailable: {exc}")
    print(f"Loaded {len(SCRIPTS)} scripts. App running on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        stop_ai()


if __name__ == "__main__":
    main()
