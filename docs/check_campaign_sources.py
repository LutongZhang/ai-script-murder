"""Verify acquired source bytes and complete script schemas for the ten levels."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.scripts import validate_script

SOURCES = ROOT / "research/script_sources/ten_levels"
CASES = (
    "ferdinand_will", "grand_hotel", "ravenel_manor", "golden_stapler",
    "corbin_ball", "new_year_1999", "game_of_scandal", "snowglobe_murder",
    "hotel_ambrose", "business_of_murder",
)


def main():
    manifest = json.loads((SOURCES / "manifest.json").read_text())
    levels = manifest["levels"]
    assert len(levels) == 10
    assert {level["level"] for level in levels} == set(range(1, 11))
    assert len({level["storyId"] for level in levels}) == 10
    assert all(level["complete"] and level["reviewComplete"]
               and not level["missingMaterials"] for level in levels)
    checked = {}

    def check_file(relative, expected_hash, expected_bytes=None):
        path = SOURCES / relative
        assert path.is_file(), f"Missing source: {relative}"
        data = path.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        assert actual == expected_hash, f"Changed source bytes: {relative}"
        if expected_bytes is not None:
            assert len(data) == expected_bytes
        checked[relative] = actual

    assets = manifest["assets"]
    asset_ids = {asset["id"] for asset in assets}
    assert len(asset_ids) == len(assets)
    for asset in assets:
        check_file(asset["file"], asset["sha256"], asset["bytes"])
        if asset.get("textFile") and asset.get("textSha256"):
            check_file(asset["textFile"], asset["textSha256"])
        for page in asset.get("pages", []):
            check_file(page["textFile"], page["sha256"])
        for member in asset.get("members", []):
            check_file(member["file"], member["sha256"], member["bytes"])
    for view in manifest["textViews"]:
        check_file(view["file"], view["sha256"])
    results = []
    for number, script_id in enumerate(CASES, 1):
        level = next(level for level in levels if level["level"] == number)
        assert set(level["assetIds"]) <= asset_ids
        assert (SOURCES / level["textFile"]).read_text().strip()
        script = json.loads((ROOT / "backend/scripts" / f"{script_id}.json").read_text())
        validate_script(script)
        source = script["source"]
        acquired = [asset for asset in assets if asset["id"] in level["assetIds"]]
        primary = next((asset for asset in acquired
                        if asset["file"].endswith((".pdf", ".zip"))), acquired[0])
        source_path = (source.get("localPath") or source.get("localFile") or source.get("pdfFile")
                       or str((SOURCES / primary["file"]).relative_to(ROOT)))
        data = (ROOT / source_path).read_bytes()
        source_hash = hashlib.sha256(data).hexdigest()
        relative = str((ROOT / source_path).relative_to(SOURCES))
        assert relative in checked, f"Source path outside the acquired manifest: {source_path}"
        assert source_hash == checked[relative]
        if source.get("sha256"):
            assert source_hash == source["sha256"]
        if source.get("archiveSha256"):
            assert source["archiveSha256"] == primary["sha256"]
        if source.get("textSha256"):
            assert source["textSha256"] == primary["textSha256"]
        for recorded in source.get("assets", []):
            recorded_path = ROOT / recorded["localPath"]
            actual_hash = hashlib.sha256(recorded_path.read_bytes()).hexdigest()
            assert actual_hash == recorded["sha256"]
            assert str(recorded_path.relative_to(SOURCES)) in checked
        results.append({
            "levelNumber": number, "scriptId": script_id, "title": script["title"],
            "storyId": level["storyId"], "roles": len(script["npcs"]),
            "sourcePath": source_path, "sourceSha256": source_hash,
            "completeSourceReviewed": True, "schemaValid": True,
            "challengeChoices": [choice["id"] for choice in
                                 script.get("killerChallenge", {}).get("choices", [])],
        })
    report = {
        "checkedAt": datetime.now(timezone.utc).isoformat(),
        "distinctCompleteStories": 10,
        "checkedSourceFiles": len(checked),
        "sourceFiles": checked,
        "levels": results,
        "scope": "Checks byte integrity and script/branch schemas. Real-model wins are verified separately in manifest.json.",
    }
    path = ROOT / "docs/playtests/ten-levels/source_integrity.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in (
        "distinctCompleteStories", "checkedSourceFiles", "levels"
    )}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
