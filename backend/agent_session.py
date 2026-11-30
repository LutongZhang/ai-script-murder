from __future__ import annotations

import json
from pathlib import Path
from threading import RLock
from typing import Any, Callable


class AgentSessionError(Exception):
    def __init__(self, message: str, status: int = 502) -> None:
        super().__init__(message)
        self.status = status


def response_schema(context: dict[str, Any]) -> dict[str, Any]:
    if context.get("mode") == "intent":
        return {
            "type": "object", "additionalProperties": False,
            "properties": {
                "intentId": {"type": "string", "enum": [a["id"] for a in context["availableIntents"]]},
                "reply": {"type": "string"},
            },
            "required": ["intentId", "reply"],
        }
    schema = json.loads(Path(__file__).with_name("npc_response.schema.json").read_text())
    if context.get("mode") == "dungeon":
        schema["properties"]["npcActionId"] = {
            "type": "string", "enum": [a["id"] for a in context["availableNpcActions"]]}
        schema["required"].append("npcActionId")
    return schema


def dialogue_payload(context: dict[str, Any], history: list[dict[str, str]],
                     question: str, resumed: bool,
                     correction: str | None) -> dict[str, Any]:
    payload = {"context": context, "question": question}
    if not resumed:
        payload["confirmedPrivateHistory"] = history[-20:]
    if correction:
        payload["formatCorrection"] = {
            "previousOutputAccepted": False,
            "error": correction,
            "instruction": (
                "上一轮输出未通过校验，未向玩家展示或保存。请重新生成本轮question的完整回答，"
                "只输出符合Schema的JSON对象。格式说明不是游戏内的新发言。"
                "遵守context中的事实、已保存记忆及线索归属，不编造事实；"
                "evidenceIds只能选context允许的线索，voteId按mode和voteOptions填写。"
            ),
        }
    return payload


class SessionPool:
    """Independent workers per account, story and role; each owns its turn lock."""

    def __init__(self, factory: Callable[[], Any], transport: str) -> None:
        self.lock = RLock()
        self.factory = factory
        self.transport = transport
        self.workers: dict[tuple[str, str, str], Any] = {}
        self.warm: Any = None

    def start(self, config: dict[str, str]) -> None:
        with self.lock:
            if self.warm is None and not self.workers:
                self.warm = self.factory()
            worker = self.warm
        if worker:
            worker.start(config)

    def for_character(self, context: dict[str, Any]) -> Any:
        key = (context.get("ownerId", ""), context["scriptId"], context["yourCharacter"]["id"])
        with self.lock:
            if key not in self.workers:
                self.workers[key] = self.warm or self.factory()
                self.warm = None
            return self.workers[key]

    def status(self) -> dict[str, Any]:
        with self.lock:
            workers = list(self.workers.values()) + ([self.warm] if self.warm else [])
        statuses = [worker.status() for worker in workers]
        running = [item for item in statuses if item["running"]]
        return {
            "transport": self.transport, "running": bool(running),
            "ready": any(item["ready"] for item in statuses),
            "pid": running[0]["pid"] if running else None,
            "pids": [item["pid"] for item in running],
            "processStarts": sum(item["processStarts"] for item in statuses),
            "sessionCount": sum(item["sessionCount"] for item in statuses),
            "lastError": next((item["lastError"] for item in statuses if item["lastError"]), ""),
            "formatRetries": sum(item["formatRetries"] for item in statuses),
            "lastFormatError": next((item["lastFormatError"] for item in statuses
                                     if item["lastFormatError"]), None),
        }

    def close(self) -> None:
        with self.lock:
            workers = list(self.workers.values()) + ([self.warm] if self.warm else [])
        for worker in workers:
            worker.close()
