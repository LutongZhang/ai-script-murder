"""Exercise the real Qwen CLI against a local model API; no provider key needed."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
from threading import Lock, Thread
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import npc_ai

REQUESTS: list[dict] = []
LOCK = Lock()


class ModelAPI(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        message = body["messages"][-1]["content"]
        if isinstance(message, list):
            message = "\n".join(part.get("text", "") for part in message if isinstance(part, dict))
        assert isinstance(message, str), "Expected user text"
        payload, _ = json.JSONDecoder().raw_decode(message[message.index('{"context":'):])
        with LOCK:
            REQUESTS.append({"body": body, "payload": payload})
        tools = [tool["function"]["name"] for tool in body["tools"]]
        assert tools == ["structured_output"], tools
        context = payload["context"]
        question = payload["question"]
        if question == "timeout":
            time.sleep(6)
        if context.get("mode") == "intent":
            result = {"intentId": context["availableIntents"][0]["id"], "reply": "先看登记。"}
        else:
            result = {
                "reply": "我会守住护士站。", "memory": "他问能否合作。",
                "emotion": "戒备", "evidenceIds": [], "voteId": None, "wantsPrivateChat": False,
            }
            if context.get("mode") == "dungeon":
                result["npcActionId"] = "wait"
            if context.get("mode") == "vote":
                result["voteId"] = context["voteOptions"][0]
            if question == "invalid" or (question == "repair" and not payload.get("formatCorrection")):
                result["evidenceIds"] = ["forged-evidence"]
        data = (
            "data: " + json.dumps({
                "id": "check", "object": "chat.completion.chunk", "created": 1,
                "model": body["model"], "choices": [{
                    "index": 0, "delta": {"role": "assistant", "tool_calls": [{
                        "index": 0, "id": "check_call", "type": "function",
                        "function": {"name": "structured_output",
                                     "arguments": json.dumps(result, ensure_ascii=False)},
                    }]}, "finish_reason": None,
                }],
            }) + "\n\ndata: " + json.dumps({
                "id": "check", "object": "chat.completion.chunk", "created": 1,
                "model": body["model"], "choices": [{
                    "index": 0, "delta": {}, "finish_reason": "tool_calls",
                }], "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            }) + "\n\ndata: [DONE]\n\n"
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


def main(command: str) -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), ModelAPI)
    Thread(target=server.serve_forever, daemon=True).start()
    saved_env = dict(os.environ)
    os.environ.update({
        "NPC_AI_PROVIDER": "qwen", "NPC_AI_QWEN_COMMAND": command,
        "NPC_AI_MODEL": "check-qwen", "NPC_AI_API_KEY": "local-check-only",
        "NPC_AI_BASE_URL": f"http://127.0.0.1:{server.server_port}/v1", "NPC_AI_TIMEOUT": "30",
        "NPC_AI_AGENTS": json.dumps({"check/b": {"model": "check-deepseek"}}),
    })
    a = {
        "sessionId": "game-1", "scriptId": "check", "yourCharacter": {"id": "a"},
        "mode": "private", "availableEvidence": [], "knownEvidence": [],
        "secret": "ONLY_ROLE_A",
    }
    b = {**a, "yourCharacter": {"id": "b"}, "secret": "ONLY_ROLE_B"}
    pool = npc_ai.AGENTS["qwen"]
    try:
        npc_ai.start_ai()
        with ThreadPoolExecutor(2) as executor:
            results = list(executor.map(lambda c: npc_ai.generate_reply(c, [], "first"), [a, b]))
        wa, wb = pool.for_character(a), pool.for_character(b)
        assert wa.session_id != wb.session_id
        assert wa.workdir.name != wb.workdir.name
        for record in REQUESTS:
            role = record["payload"]["context"]["yourCharacter"]["id"]
            other = "ONLY_ROLE_B" if role == "a" else "ONLY_ROLE_A"
            assert other not in json.dumps(record["body"], ensure_ascii=False)
            assert record["body"]["model"] == ("check-qwen" if role == "a" else "check-deepseek")
        print("PASS concurrent roles, model overrides, tools and secret isolation", flush=True)

        a["lastResponseId"] = results[0]["_responseId"]
        session = wa.session_id
        for i in range(7):
            result = npc_ai.generate_reply(a, [], "continue")
            assert wa.session_id == session, "Expected explicit session resume"
            assert result["_responseId"] != a["lastResponseId"]
            a["lastResponseId"] = result["_responseId"]
            assert "confirmedPrivateHistory" not in REQUESTS[-1]["payload"]
        print("PASS resume beyond six player turns and unique response IDs", flush=True)

        npc_ai.generate_reply(a, [], "uncommitted")
        result = npc_ai.generate_reply(a, [{"question": "saved", "response": "confirmed"}], "retry")
        assert wa.session_id != session
        assert REQUESTS[-1]["payload"]["confirmedPrivateHistory"][0]["question"] == "saved"
        a["lastResponseId"] = result["_responseId"]
        session = wa.session_id
        a["sessionId"] = "game-2"
        result = npc_ai.generate_reply(a, [], "new game")
        assert wa.session_id != session
        a["lastResponseId"] = result["_responseId"]
        other_story = {**a, "scriptId": "other-story"}
        npc_ai.generate_reply(other_story, [], "other story")
        assert pool.for_character(other_story).session_id != wa.session_id
        print("PASS discarded turns, restart and story isolation", flush=True)

        session = wa.session_id
        os.environ["NPC_AI_MODEL"] = "check-other-model"
        result = npc_ai.generate_reply(a, [], "switch model")
        assert wa.session_id != session and REQUESTS[-1]["body"]["model"] == "check-other-model"
        a["lastResponseId"] = result["_responseId"]
        session = wa.session_id
        os.environ["NPC_AI_API_KEY"] = "changed-local-key"
        result = npc_ai.generate_reply(a, [], "switch key")
        assert wa.session_id != session
        a["lastResponseId"] = result["_responseId"]
        print("PASS model and credential changes rebuild the session", flush=True)

        session = wa.session_id
        result = npc_ai.generate_reply(a, [], "repair")
        assert wa.session_id == session and wa.format_retries == 1
        assert not result["evidenceIds"] and REQUESTS[-1]["payload"]["formatCorrection"]
        a["lastResponseId"] = result["_responseId"]
        try:
            npc_ai.generate_reply(a, [], "invalid")
            raise AssertionError("Invalid evidence accepted")
        except npc_ai.AIError:
            assert wa.session_id is None and wa.workdir is None and wa.format_retries == 2
        print("PASS one semantic repair; repeated invalid evidence discarded", flush=True)

        for mode in ("private", "public", "vote", "invite"):
            context = {**deepcopy(a), "mode": mode, "voteOptions": ["b"]}
            npc_ai.generate_reply(context, [], mode)
        print("PASS private, public, vote and invitation schemas", flush=True)

        a.pop("lastResponseId", None)
        os.environ["NPC_AI_TIMEOUT"] = "4"
        started = time.monotonic()
        try:
            npc_ai.generate_reply(a, [], "timeout")
            raise AssertionError("Timeout accepted")
        except npc_ai.AIError as exc:
            assert exc.status == 504
            assert time.monotonic() - started < 5.5
            assert wa.process is None and wa.session_id is None and wa.workdir is None
        print("PASS wall timeout, process reaping and cache cleanup", flush=True)

        os.environ["NPC_AI_QWEN_COMMAND"] = "/nonexistent/qwen"
        try:
            npc_ai.generate_reply(a, [], "missing CLI")
            raise AssertionError("Missing CLI accepted")
        except npc_ai.AIError as exc:
            assert exc.status == 503
        os.environ["NPC_AI_PROVIDER"] = "unknown"
        try:
            npc_ai.generate_reply(a, [], "bad provider")
            raise AssertionError("Unknown provider accepted")
        except npc_ai.AIError as exc:
            assert exc.status == 503
        assert "local-check-only" not in json.dumps(npc_ai.ai_status())
        print("PASS configuration errors and status without credentials", flush=True)
    finally:
        npc_ai.stop_ai()
        server.shutdown()
        server.server_close()
        os.environ.clear()
        os.environ.update(saved_env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--command", default="qwen")
    main(parser.parse_args().command)
