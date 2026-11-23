"""Check book isolation and irreversible preparation without generating dialogue."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.game import Game, GameError
from backend.scripts import SCRIPT_DIR, branch_case, script_fingerprint, validate_script
from check_campaign_sources import CASES


def no_model(*args, **kwargs):
    raise AssertionError("This check must not generate dialogue or votes")


def check_public_sources(game):
    public = game.state()["case"]
    provenance = public.get("source") or {}
    assert not {"note", "adaptation", "references", "assets"} & provenance.keys()
    assert not {"sourceResearch", "sourceIntegrity", "killerChallenge", "truth"} & public.keys()
    assert provenance["url"] == game.case["source"]["url"]


def check_context(game):
    state = game.state()
    check_public_sources(game)
    assert state["result"] is None
    assert state["player"]["intro"] == game.books[game.data["player"]]["intro"]
    assert all(set(role) == {"id", "name", "role", "publicProfile", "emotion"}
               for role in state["roles"])
    for npc in game.case["npcs"]:
        if npc["id"] == game.data["player"]:
            continue
        context = game.context(game.data, npc["id"], "private")
        assert not {"killer", "truth", "revealTimeline"} & context.keys()
        assert set(context["playerCharacter"]) == {"id", "name", "role", "publicProfile"}
        assert context["yourCharacter"]["intro"] == game.books[npc["id"]]["intro"]
        expected = game.data["public"] | game.data["hands"][npc["id"]]
        assert {item["id"] for item in context["knownEvidence"]} == expected
        assert context["caseBackground"]["publicTimeline"] == [
            event for event in game.case["timeline"] if event["unlocked_by_default"]
        ]
        assert "privateChats" not in context
    reveal = game.result(game.data)
    assert {role["id"] for role in reveal["characters"]} == {
        role["id"] for role in game.case["npcs"]
    }
    assert {item["id"] for item in reveal["evidence"]} == {
        item["id"] for item in game.case["evidence"]
    }
    for role in reveal["characters"]:
        assert role["intro"] == game.books[role["id"]]["intro"]
        assert role["facts"] == game.person(role["id"])["facts"]
        assert len(role["relationships"]) == len(game.case["npcs"]) - 1
    assert game.restore_checkpoint(game.checkpoint()) == state


def main():
    results = []
    for script_id in CASES:
        source = json.loads((SCRIPT_DIR / f"{script_id}.json").read_text())
        validate_script(source)
        roles = source["npcs"]
        check_public_sources(Game(source, no_model))
        for role in roles:
            game = Game(source, no_model)
            game.start(role["id"])
            check_context(game)
        choices = source.get("killerChallenge", {}).get("choices", [])
        for choice in choices:
            game = Game(source, no_model)
            game.start(mode="killer")
            state = game.state()
            assert state["hand"] == state["publicEvidence"] == state["locations"] == []
            assert state["case"]["timeline"] == []
            game.advance()
            try:
                game.advance()
            except GameError:
                pass
            else:
                raise AssertionError("An unchosen preparation was allowed to advance")
            game.prepare(choice["id"])
            expected = branch_case(deepcopy(game.source_case), choice["id"])
            assert game.case == expected
            check_context(game)
            try:
                game.prepare(choice["id"])
            except GameError:
                pass
            else:
                raise AssertionError("An executed case was allowed to change")
        results.append({"scriptId": script_id, "caseFingerprint": script_fingerprint(source),
                        "rolesChecked": len(roles),
                        "preparationsChecked": len(choices), "publicSourceIsolation": True})
    destination = ROOT / "docs/playtests/ten-levels/gameplay_integrity.json"
    destination.write_text(json.dumps({
        "scope": "Mechanical public source and book/context isolation, complete reveal, checkpoint restoration, "
                 "and irreversible preparation; no model calls or votes.",
        "levels": results,
    }, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(results, ensure_ascii=False))


if __name__ == "__main__":
    main()
