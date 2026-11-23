"""Recheck one saved real-model win for every currently published level."""
from __future__ import annotations

import json
from pathlib import Path

from campaign_verify import ROOT, SCRIPT_DIR, story, validate_script, verify_run
from check_campaign_sources import CASES


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    destination = ROOT / "docs/playtests/ten-levels"
    ledger = read(destination / "manifest.json")
    selected = []
    for level, script_id in enumerate(CASES, 1):
        current = read(SCRIPT_DIR / f"{script_id}.json")
        validate_script(current)
        matches = [
            entry for entry in ledger["runs"]
            if entry["scriptId"] == script_id and entry["levelNumber"] == level
            and entry["escaped"]
            and story(read(ROOT / entry["files"]["script"]["path"])) == story(current)
        ]
        assert matches, f"第 {level} 关 {script_id} 没有匹配当前故事的真实通关记录"
        assert current.get("verification") == "verified", f"第 {level} 关尚未标记体验通过"
        selected.append((script_id, matches[-1]["run"]))
    results = [verify_run(script_id, run, saved=True) for script_id, run in selected]
    assert all(entry["escaped"] and entry["publishedStoryMatches"] for entry in results)
    assert read(destination / "manifest.json")["verifiedLevels"] == list(range(1, 11))
    print(json.dumps({
        "verifiedLevels": list(range(1, 11)),
        "scope": "Saved logs, actual checkpoints, all independent ballots and full reveals; no model calls.",
        "wins": [{
            "level": entry["levelNumber"], "scriptId": entry["scriptId"],
            "run": entry["run"], "votes": entry["voteCounts"],
            "recordedRealModelCalls": entry["realModelCalls"],
        } for entry in results],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
