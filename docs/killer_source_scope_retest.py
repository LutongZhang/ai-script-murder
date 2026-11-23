"""Real-model regression over a completed game's visible evidence.

This does not advance or alter a game, produce an in-game vote, or replace a
recorded reply. It uses only the selected NPC's original private information
and the actual public table. Checkpoints are trusted, local playtest files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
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
from backend.scripts import load_scripts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("ophelie", "gaspard", "guest", "chef", "handyman"))
    parser.add_argument("--request", required=True)
    parser.add_argument("--question")
    parser.add_argument("--run", default="round2")
    args = parser.parse_args()
    if not args.run.replace("-", "").replace("_", "").isalnum():
        parser.error("run must contain only letters, digits, hyphens or underscores")
    case_id = "rain_lock" if args.role in {"guest", "chef", "handyman"} else "ravenel_manor"
    source = Path("/tmp") / f"killer-foreground-{case_id}-{args.run}.pickle"
    output = ROOT / "docs/playtests/source-scope-regression.jsonl"
    if output.exists():
        for line in output.read_text().splitlines():
            prior = json.loads(line)
            if prior["request"] == args.request and prior["ok"]:
                if (prior["roleId"] != args.role or prior.get("run", "round2") != args.run
                        or (args.question is not None and prior["question"] != args.question)):
                    raise ValueError("Request reused for a different regression")
                print(json.dumps({**prior, "cached": True}, ensure_ascii=False))
                return
    fingerprint = hashlib.sha256(source.read_bytes()).hexdigest()
    saved = pickle.loads(source.read_bytes())
    case = load_scripts()[case_id]
    game = Game(case, generate_reply)
    game.data = saved["data"]
    game.version = saved["version"]
    # Build a separate inference input, never modify game.data or checkpoint.
    # Do not provide the full reveal or any other character's private book.
    context = game.context(game.data, args.role, "vote")
    phase = next(p for p in game.phases if p["kind"] == "accusation")
    context["round"] = phase["label"]
    context["rules"] = {
        "mode": case["mode"]["label"], "objective": phase["objective"],
        "allowedActions": phase["actions"],
    }
    question = args.question or (
        "请依据你自己的经历和目前公开材料，重新独立判断指认谁。"
        "reply通常80至160字，说明最关键依据和仍未核实的部分，"
        "区分亲见、他人证词、自述与推断。voteId从voteOptions独立选择。"
    )
    event = {
        "request": args.request, "kind": "standalone_model_regression",
        "scriptId": case_id, "roleId": args.role, "ok": False,
        "run": args.run,
        "basis": f"actual {args.run} public table and this NPC's own information",
        "question": question,
    }
    began = time.monotonic()
    try:
        result = generate_reply(context, game.data["privateChats"][args.role], question)
        event.update(ok=True, reply=result["reply"], voteId=result["voteId"])
        print(json.dumps(event, ensure_ascii=False), flush=True)
    except Exception as exc:
        event["error"] = str(exc)
        raise
    finally:
        event["seconds"] = round(time.monotonic() - began, 2)
        event["checkpointUnchanged"] = hashlib.sha256(source.read_bytes()).hexdigest() == fingerprint
        with output.open("a", encoding="utf-8") as target:
            target.write(json.dumps(event, ensure_ascii=False) + "\n")
        stop_ai()


if __name__ == "__main__":
    main()
