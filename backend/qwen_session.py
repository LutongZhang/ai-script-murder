from __future__ import annotations

import json
import math
import os
import shutil
import signal
import subprocess
from tempfile import TemporaryDirectory
from threading import RLock
from typing import Any
from uuid import uuid4

if __package__:
    from .agent_session import AgentSessionError, dialogue_payload, response_schema
else:
    from agent_session import AgentSessionError, dialogue_payload, response_schema


# Qwen Code 0.29.1: leave only structured_output available to the model.
# max-tool-calls=0 also blocks execution of any newly added ordinary tools.
EXCLUDED_TOOLS = (
    "read_file", "edit", "notebook_edit", "run_shell_command", "get_goal", "update_goal",
    "web_fetch", "tool_call", "tool_search", "read_mcp_resource", "agent", "list_agents",
    "task_stop", "send_message", "skill", "manage_memory", "search_memory", "report_findings",
    "enter_worktree", "exit_worktree", "record_artifact", "cron_create", "cron_list",
    "cron_delete", "loop_wakeup", "autofix_pr",
)


class QwenWorker:
    """One role's isolated Qwen Code cache; launch a CLI turn and resume by ID."""

    def __init__(self) -> None:
        self.lock = RLock()
        self.process: subprocess.Popen | None = None
        self.workdir: TemporaryDirectory | None = None
        self.configuration: tuple[str, ...] | None = None
        self.game_id: str | None = None
        self.session_id: str | None = None
        self.last_response_id: str | None = None
        self.starts = 0
        self.ready = False
        self.last_error = ""
        self.last_format_error: dict[str, Any] | None = None
        self.format_retries = 0

    def status(self) -> dict[str, Any]:
        process = self.process
        running = process is not None and process.poll() is None
        return {
            "transport": "cli", "running": running, "ready": self.ready,
            "pid": process.pid if running else None, "processStarts": self.starts,
            "sessionCount": int(self.session_id is not None), "lastError": self.last_error,
            "formatRetries": self.format_retries, "lastFormatError": self.last_format_error,
        }

    def start(self, config: dict[str, str]) -> None:
        self.ready = False
        if not shutil.which(config["command"]):
            self.last_error = "找不到 Qwen Code，请设置 NPC_AI_QWEN_COMMAND 为 CLI 路径。"
            raise AgentSessionError(self.last_error, 503)
        if not config["key"] or not config["model"]:
            self.last_error = "Qwen Code API 模式需要 NPC_AI_API_KEY 和 NPC_AI_MODEL。"
            raise AgentSessionError(self.last_error, 503)
        self.last_error = ""
        self.ready = True

    def _kill(self) -> None:
        process = self.process
        if process and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()

    def invalidate(self, role_id: str, reason: str = "") -> None:
        with self.lock:
            self._kill()
            if self.workdir:
                self.workdir.cleanup()
            self.workdir = None
            self.session_id = self.last_response_id = self.game_id = None
            self.configuration = None
            self.last_error = reason
            self.ready = False

    def close(self) -> None:
        self._kill()
        self.invalidate("")

    def reply(self, config: dict[str, str], system_prompt: str, context: dict[str, Any],
              history: list[dict[str, str]], question: str,
              format_correction: str | None = None) -> tuple[str, str]:
        system_prompt += (
            "\n提交方式：以上JSON字段是structured_output工具的参数。"
            "必须调用structured_output工具提交完整回答；不要在普通文本中输出JSON，"
            "不要在调用工具前后另写发言或说明。"
        )
        with self.lock:
            try:
                self.start(config)
                configuration = tuple(config[k] for k in ("command", "model", "base_url", "key"))
                configuration += (system_prompt,)
                if (self.configuration != configuration or self.game_id != context["sessionId"]
                        or self.last_response_id != context.get("lastResponseId")):
                    self.invalidate("")
                if self.workdir is None:
                    self.workdir = TemporaryDirectory(prefix="npc-qwen-session-")
                self.configuration = configuration
                self.game_id = context["sessionId"]
                timeout = float(config["timeout"])
                if not 0 < timeout <= 600:
                    raise AgentSessionError("NPC_AI_TIMEOUT 必须是 0 到 600 之间的秒数。", 503)
                command = [
                    shutil.which(config["command"]), "--safe-mode", "--auth-type", "openai",
                    "--model", config["model"], "--openai-base-url", config["base_url"],
                    "--output-format", "json", "--chat-recording=true",
                    "--max-session-turns", "6", "--max-wall-time", str(math.ceil(timeout)),
                    "--max-tool-calls=0", "--system-prompt", system_prompt,
                    "--json-schema", json.dumps(response_schema(context), ensure_ascii=False),
                    "-p", "根据标准输入中的context和question回应，用structured_output提交完整JSON回答。",
                ]
                command.extend("--exclude-tools=" + name for name in EXCLUDED_TOOLS)
                if self.session_id:
                    command.extend(["--resume", self.session_id])
                payload = dialogue_payload(context, history, question, bool(self.session_id),
                                           format_correction)
                workdir = self.workdir.name
                self.process = subprocess.Popen(
                    command, cwd=workdir, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, text=True, encoding="utf-8", start_new_session=True,
                    env={
                        **os.environ, "OPENAI_API_KEY": config["key"],
                        "QWEN_HOME": workdir + "/config", "QWEN_RUNTIME_DIR": workdir + "/runtime",
                        "QWEN_CODE_SYSTEM_SETTINGS_PATH": workdir + "/system.json",
                        "QWEN_CODE_SYSTEM_DEFAULTS_PATH": workdir + "/defaults.json",
                    },
                )
                self.starts += 1
                self.ready = True
                stdout, _ = self.process.communicate(
                    json.dumps(payload, ensure_ascii=False), timeout=timeout)
                if self.process.returncode:
                    raise AgentSessionError(
                        "Qwen Code 请求失败，本轮未保存。请检查 CLI 版本、模型、API Key 与网络。")
                events = json.loads(stdout)
                if not isinstance(events, list):
                    raise ValueError("Expected Qwen events")
                results = [e for e in events if isinstance(e, dict) and e.get("type") == "result"]
                final = results[-1] if results else {}
                if (final.get("subtype") != "success" or final.get("is_error")
                        or not isinstance(final.get("session_id"), str) or not final["session_id"]):
                    raise ValueError("Incomplete Qwen result")
                # Ignore intermediate assistant messages and reasoning.
                result = final.get("structured_result")
                text = json.dumps(result, ensure_ascii=False) if result is not None else final.get("result")
                if not isinstance(text, str) or not text.strip():
                    raise ValueError("Missing Qwen answer")
                self.session_id = final["session_id"]
                self.last_response_id = "qwen/" + str(uuid4())
                self.last_error = ""
                return text, self.last_response_id
            except subprocess.TimeoutExpired as exc:
                error = AgentSessionError("Qwen Code 回答超时，本轮未保存，请重试。", 504)
                self.invalidate("", str(error))
                raise error from exc
            except (AgentSessionError, OSError, ValueError, KeyError, TypeError) as exc:
                error = exc if isinstance(exc, AgentSessionError) else AgentSessionError(
                    "Qwen Code 返回无效结果或无法运行，本轮未保存，请检查 CLI 版本与配置。")
                self.invalidate("", str(error))
                raise error from exc
            finally:
                if self.process:
                    for stream in (self.process.stdin, self.process.stdout, self.process.stderr):
                        if stream:
                            stream.close()
                    self.process = None
