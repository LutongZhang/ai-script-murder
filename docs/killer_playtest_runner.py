"""Foreground playtest actions using the real Game and traex provider.

The local checkpoint saves only state produced by successful Game methods and
locks the run to a script fingerprint. Separate foreground commands can continue
the same game without a background server.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["NPC_AI_PROVIDER"] = "traex"
os.environ["NPC_AI_MODEL"] = "Doubao-Seed-2.1-Turbo"
os.environ["NPC_AI_TIMEOUT"] = "120"

from backend.game import Game
from backend.npc_ai import generate_reply, stop_ai
from backend.scripts import SCRIPT_DIR, script_fingerprint, validate_script


def display(event):
    summary = dict(event)
    if summary.get("result"):
        result = summary["result"]
        summary["result"] = {key: result[key] for key in (
            "votes", "accusedName", "tiedNames", "groupSolved", "goals",
        )}
        summary["result"].update(characters=len(result["characters"]), evidence=len(result["evidence"]))
    if summary.get("visibleState"):
        state = summary.pop("visibleState")
        summary["player"] = state["player"]
        summary["phaseKind"] = state["phaseKind"]
    print(json.dumps(summary, ensure_ascii=False), flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("case")
    parser.add_argument("run")
    parser.add_argument("action", choices=(
        "start", "state", "advance", "private", "search", "publish",
        "discuss", "ai_turn", "vote", "initiative", "respond_invitation", "prepare",
    ))
    parser.add_argument("--args", default="{}")
    parser.add_argument("--request", required=True, help="Unique action ID; repeated commands are idempotent.")
    options = parser.parse_args()
    if not options.run.replace("-", "").replace("_", "").isalnum():
        parser.error("run must contain only letters, digits, hyphens or underscores")
    if not options.case.replace("_", "").isalnum():
        parser.error("case must contain only letters, digits or underscores")
    script_path = SCRIPT_DIR / f"{options.case}.json"
    if not script_path.is_file():
        parser.error("case must name an existing script")
    script = json.loads(script_path.read_text(encoding="utf-8"))
    validate_script(script)
    if script["id"] != options.case:
        parser.error("case must match the script ID")
    base = Path("/tmp") / f"killer-foreground-{options.case}-{options.run}"
    # A second action must not read and overwrite a checkpoint still in use.
    run_lock = base.with_suffix(".lock").open("a")
    try:
        fcntl.flock(run_lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        run_lock.close()
        parser.error("An action is already running for this game; wait for its completion.")
    checkpoint = base.with_suffix(".checkpoint.json")
    frozen = base.with_suffix(".script.json")
    log = base.with_suffix(".jsonl")
    visible = base.with_suffix(".state.json")
    calls = []

    def real_model(context, history, question):
        begin = time.monotonic()
        reply = generate_reply(context, history, question)
        calls.append({
            "npcId": context["yourCharacter"]["id"], "mode": context["mode"],
            "seconds": round(time.monotonic() - begin, 2),
            "contextFingerprint": script_fingerprint(context),
            "replyFingerprint": script_fingerprint(reply),
            "provider": "traex", "model": "Doubao-Seed-2.1-Turbo",
        })
        return reply

    game = Game(script, real_model)
    requests = {}
    if checkpoint.exists():
        saved = json.loads(checkpoint.read_text(encoding="utf-8"))
        game.restore_checkpoint(saved["game"])
        requests = saved.get("requests", {})
        if options.request in requests:
            prior = requests[options.request]
            if prior["action"] != options.action or prior["args"] != json.loads(options.args):
                raise ValueError("Request ID was reused for a different action.")
            display({**prior, "cached": True})
            return
        if options.action == "start":
            raise ValueError("This run already exists; use a different run label.")
    elif options.action != "start":
        raise ValueError("Start the run before continuing it.")
    elif base.with_suffix(".pickle").exists():
        raise ValueError("A legacy checkpoint exists; use a new run label.")

    args = json.loads(options.args)
    before = game.state()
    begun = time.monotonic()
    event = {"action": options.action, "args": args, "request": options.request, "ok": False,
             "caseFingerprint": game.source_fingerprint}
    try:
        output = getattr(game, options.action)(**args)
        event["ok"] = True
        after = game.state()
        event.update(
            phase=after["phaseId"], pending=after["pendingSpeakers"],
            newBoard=after["board"][len(before["board"]):],
            newPrivate={role: turns[len(before["privateChats"].get(role, [])):]
                        for role, turns in after["privateChats"].items()
                        if len(turns) > len(before["privateChats"].get(role, []))},
            handIds=[item["id"] for item in after["hand"]],
            publicIds=[item["id"] for item in after["publicEvidence"]],
            result=after["result"],
            storyVariant=after.get("storyVariant", "original"),
            preparation=after.get("preparation"),
            activeCaseFingerprint=script_fingerprint(game.case),
        )
        if options.action in {"start", "state"}:
            event["visibleState"] = after
        if "searchResult" in output:
            event["searchResult"] = output["searchResult"]
        requests[options.request] = event
        checkpoint.write_text(json.dumps({"game": game.checkpoint(), "requests": requests},
                                        ensure_ascii=False, indent=2), encoding="utf-8")
        if options.action == "start":
            frozen.write_text(json.dumps(game.source_case, ensure_ascii=False, indent=2),
                              encoding="utf-8")
        visible.write_text(json.dumps(after, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        event.update(error=str(exc), errorType=type(exc).__name__,
                     status=getattr(exc, "status", None))
        raise
    finally:
        event.update(seconds=round(time.monotonic() - begun, 2), aiCalls=calls)
        with log.open("a", encoding="utf-8") as target:
            target.write(json.dumps(event, ensure_ascii=False) + "\n")
        display(event)
        stop_ai()


if __name__ == "__main__":
    main()
