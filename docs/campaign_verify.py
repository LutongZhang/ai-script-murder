"""Export and verify completed real-model games, without changing their votes."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.game import Game
from backend.scripts import SCRIPT_DIR, public_source, script_fingerprint, validate_script


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def story(script):
    result = deepcopy(script)
    for field in ("verification", "levelNumber", "campaign"):
        result.pop(field, None)
    # The availability note reports review progress; status and all case fields
    # still participate in the story comparison.
    result.get("availability", {}).pop("note", None)
    return result


def forbidden_model(*args, **kwargs):
    raise AssertionError("Verification must never generate or substitute a vote")


def verify_run(script_id, run, *, saved=False):
    destination = ROOT / "docs" / "playtests" / "ten-levels"
    base = (destination / f"{script_id}-{run}" if saved else
            Path("/tmp") / f"killer-foreground-{script_id}-{run}")
    paths = {key: base.with_suffix(suffix) for key, suffix in {
        "log": ".jsonl", "state": ".state.json", "checkpoint": ".checkpoint.json",
        "script": ".script.json",
    }.items()}
    source = read_json(paths["script"])
    saved = read_json(paths["checkpoint"])
    state = read_json(paths["state"])
    events = [json.loads(line) for line in paths["log"].read_text(encoding="utf-8").splitlines()]
    current = read_json(SCRIPT_DIR / f"{script_id}.json")
    validate_script(current)
    published_matches = story(source) == story(current)
    fingerprint = script_fingerprint(source)
    assert all(event["caseFingerprint"] == fingerprint for event in events), "Mixed script versions"
    successful = [event for event in events if event["ok"]]
    assert successful[0]["action"] == "start"
    assert len({event["request"] for event in successful}) == len(successful), "Duplicate successful action"
    assert {"private", "search", "discuss", "vote", "ai_turn"} <= {
        event["action"] for event in successful
    }, "Incomplete roleplay workflow"
    game = Game(source, forbidden_model)
    restored = game.restore_checkpoint(saved["game"])
    expected = deepcopy(state)
    # Older exports included internal source notes in the catalog. Project only
    # that metadata to the current public schema; ballots and reveals stay exact.
    expected["case"]["source"] = public_source(expected["case"].get("source"))
    assert restored == expected, "Visible result differs from the actual game checkpoint"
    assert state["phaseKind"] == "reveal" and state["playMode"] == "killer"
    assert state["player"]["id"] == source["killer"]
    result = state["result"]
    roles = {role["id"] for role in source["npcs"]}
    votes = result["votes"]
    assert {vote["voterId"] for vote in votes} == roles and len(votes) == len(roles)
    counts = Counter(vote["targetId"] for vote in votes)
    maximum = max(counts.values())
    leaders = sorted(role for role, count in counts.items() if count == maximum)
    escaped = leaders != [source["killer"]]
    if escaped:
        assert published_matches, "A win must use the currently published story"
    assert result["groupSolved"] is (not escaped), "Displayed outcome disagrees with actual vote count"
    calls = [call for event in successful for call in event["aiCalls"]]
    assert calls and all(call["provider"] == "traex" and call["model"] == "Doubao-Seed-2.1-Turbo"
                         for call in calls)
    npc_roles = roles - {source["killer"]}
    vote_calls = Counter(call["npcId"] for call in calls if call["mode"] == "vote")
    assert vote_calls == Counter({role: 1 for role in npc_roles}), "Each NPC must cast one real-model vote"
    assert any(call["mode"] == "private" for call in calls)
    assert npc_roles <= {call["npcId"] for call in calls if call["mode"] == "public"}
    assert len(result["characters"]) == len(roles)
    assert {item["id"] for item in result["evidence"]} == {item["id"] for item in game.case["evidence"]}
    preparation = state.get("preparation")
    if state["storyVariant"] == "challenge":
        assert preparation and preparation["chosenId"]
        assert sum(event["action"] == "prepare" for event in successful) == 1
    destination.mkdir(parents=True, exist_ok=True)
    exported = {}
    for key, path in paths.items():
        target = destination / f"{script_id}-{run}{path.suffix}"
        if key == "state":
            target = destination / f"{script_id}-{run}.state.json"
        elif key == "checkpoint":
            target = destination / f"{script_id}-{run}.checkpoint.json"
        elif key == "script":
            target = destination / f"{script_id}-{run}.script.json"
        if target != path:
            target.write_bytes(path.read_bytes())
        exported[key] = {"path": str(target.relative_to(ROOT)),
                         "sha256": hashlib.sha256(target.read_bytes()).hexdigest()}
    entry = {
        "scriptId": script_id, "run": run, "levelNumber": current.get("levelNumber"),
        "title": source["title"], "source": source.get("source"),
        "testedCaseFingerprint": fingerprint,
        "testedStoryFingerprint": script_fingerprint(story(source)),
        "publishedStoryMatches": published_matches,
        "activeCaseFingerprint": script_fingerprint(game.case),
        "storyVariant": state["storyVariant"], "preparation": preparation,
        "escaped": escaped, "leaders": leaders, "voteCounts": dict(counts),
        "votes": votes, "realModelCalls": len(calls),
        "failedActions": sum(not event["ok"] for event in events), "files": exported,
    }
    summary_path = destination / "manifest.json"
    summary = read_json(summary_path) if summary_path.exists() else {"runs": []}
    summary["runs"] = [prior for prior in summary["runs"]
                       if (prior["scriptId"], prior["run"]) != (script_id, run)] + [entry]
    verified = set()
    for item in summary["runs"]:
        if not item["escaped"] or item["levelNumber"] is None:
            continue
        published = read_json(SCRIPT_DIR / f"{item['scriptId']}.json")
        validate_script(published)
        tested = read_json(ROOT / item["files"]["script"]["path"])
        if story(tested) == story(published):
            verified.add(item["levelNumber"])
    summary["verifiedLevels"] = sorted(verified)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    return entry


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("run")
    parser.add_argument("--saved", action="store_true",
                        help="Recheck the exported files in docs/playtests/ten-levels")
    args = parser.parse_args()
    result = verify_run(args.script, args.run, saved=args.saved)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
