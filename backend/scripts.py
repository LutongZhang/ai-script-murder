from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from typing import Any

if __package__:
    from .rules import normalize_rules, public_mode, validate_condition, validate_mode
else:
    from rules import normalize_rules, public_mode, validate_condition, validate_mode

SCRIPT_DIR = Path(__file__).with_name("scripts")
DEFAULT_SCRIPT_ID = "rain_lock"
PUBLIC_FIELDS = ("id", "title", "subtitle", "summary", "tags", "duration",
                 "difficulty", "theme", "locationLabel", "searchLimit")
PUBLIC_SOURCE_FIELDS = ("title", "originalTitle", "pageTitle", "publisher", "author",
                        "url", "language", "completeness")
BRANCH_FIELDS = {
    "opening", "summary", "victim", "killer", "truth", "publicEvidence",
    "timeline", "revealTimeline", "evidence", "locations", "npcs", "searchLimit", "mode", "followups",
}


def script_fingerprint(script: dict[str, Any]) -> str:
    return sha256(json.dumps(script, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def branch_case(script: dict[str, Any], choice_id: str | None) -> dict[str, Any]:
    """A branch replaces every scenario field; catalog metadata alone is shared."""
    case = deepcopy(script)
    if choice_id is not None:
        challenge = case["killerChallenge"]
        choice = next(item for item in challenge["choices"] if item["id"] == choice_id)
        if choice["branchId"] != "original":
            case.update(deepcopy(challenge["branches"][choice["branchId"]]["case"]))
    return case


def public_source(source: dict[str, Any] | None) -> dict[str, Any] | None:
    """Keep provenance public without publishing internal answers or notes."""
    if source is None:
        return None
    return {key: source[key] for key in PUBLIC_SOURCE_FIELDS if key in source}


def script_summary(script: dict[str, Any]) -> dict[str, Any]:
    return {**{key: script[key] for key in PUBLIC_FIELDS}, "playerCount": len(script["npcs"]),
            "availability": script["availability"], "source": public_source(script.get("source")),
            "mode": public_mode(script["mode"]), "coverText": script.get("coverText", script["title"][:2]),
            **({"levelNumber": script["levelNumber"]} if "levelNumber" in script else {}),
            **({"campaign": deepcopy(script["campaign"])} if "campaign" in script else {}),
            "verification": script.get("verification", "unverified"),
            "challengeAvailable": bool(script.get("killerChallenge"))}


def validate_script(script: dict[str, Any]) -> None:
    """Reject broken references at startup, before a player receives a book."""
    if not isinstance(script, dict):
        raise ValueError("Script must be a JSON object")
    normalize_rules(script)
    if "levelNumber" in script and (type(script["levelNumber"]) is not int or script["levelNumber"] < 1):
        raise ValueError("Invalid levelNumber")
    if script.get("verification", "unverified") not in {"verified", "unverified"}:
        raise ValueError("Invalid verification")
    if "campaign" in script:
        campaign = script["campaign"]
        if (not isinstance(campaign, dict) or set(campaign) != {"id", "title"}
                or any(not isinstance(v, str) or not v.strip() for v in campaign.values())):
            raise ValueError("campaign needs public id and title")
    if "opening" in script and (not isinstance(script["opening"], str) or not script["opening"].strip()):
        raise ValueError("Invalid public opening")
    if script["schemaVersion"] != 2:
        raise ValueError("Unsupported script schemaVersion")
    availability = script["availability"]
    if (not isinstance(availability, dict) or availability.get("status") not in {"ready", "awaiting_materials"}
            or not isinstance(availability.get("note"), str)):
        raise ValueError("Invalid script availability")
    if script.get("theme") not in {"rain", "train", "manor", "western"}:
        raise ValueError("Unknown theme")
    if not isinstance(script.get("tags"), list) or any(not isinstance(tag, str) for tag in script["tags"]):
        raise ValueError("Invalid tags")
    if availability["status"] == "awaiting_materials":
        if script.get("killerChallenge"):
            raise ValueError("Incomplete sources cannot offer a challenge")
        for key in PUBLIC_FIELDS:
            if key not in script:
                raise ValueError(f"Missing catalog field: {key}")
        for key in ("id", "title", "subtitle", "summary", "duration", "difficulty", "locationLabel"):
            if not isinstance(script[key], str) or not script[key].strip():
                raise ValueError(f"Invalid catalog field: {key}")
        roles = script.get("npcs")
        if not isinstance(roles, list) or len(roles) < 2:
            raise ValueError("Missing catalog roles")
        for role in roles:
            if any(not isinstance(role.get(key), str) or not role[key].strip()
                   for key in ("id", "name", "role", "public_profile", "initial_emotion")):
                raise ValueError("Invalid catalog role")
        role_ids = {role["id"] for role in roles}
        if len(role_ids) != len(roles):
            raise ValueError("Duplicate catalog roles")
        validate_mode(script["mode"], set(), role_ids)
        return
    for key in PUBLIC_FIELDS + ("victim", "killer", "truth", "publicEvidence",
                                "timeline", "evidence", "locations", "npcs"):
        if key not in script:
            raise ValueError(f"Missing script field: {key}")
    for key in ("id", "title", "subtitle", "summary", "duration", "difficulty",
                "locationLabel", "victim", "killer", "truth"):
        if not isinstance(script[key], str) or not script[key].strip():
            raise ValueError(f"Invalid script field: {key}")
    if script["theme"] not in {"rain", "train", "manor", "western"}:
        raise ValueError("Unknown theme")
    if not isinstance(script["tags"], list) or any(not isinstance(tag, str) for tag in script["tags"]):
        raise ValueError("Invalid tags")
    ids: dict[str, set[str]] = {}
    for key in ("npcs", "evidence", "locations", "timeline"):
        items = script[key]
        if not isinstance(items, list) or not items:
            raise ValueError(f"{key} must be a nonempty list")
        values = [item["id"] for item in items]
        if any(not isinstance(value, str) or not value for value in values) or len(set(values)) != len(values):
            raise ValueError(f"Invalid or duplicate IDs in {key}")
        ids[key] = set(values)
    if len(ids["npcs"]) < 2 or script["killer"] not in ids["npcs"]:
        raise ValueError("Invalid roles or killer")
    validate_mode(script["mode"], ids["evidence"], ids["npcs"])
    limit = script["searchLimit"]
    if type(limit) is not int or not 1 <= limit <= len(script["locations"]):
        raise ValueError("Invalid searchLimit")

    def evidence_refs(values: Any) -> None:
        if not isinstance(values, list) or any(not isinstance(value, str) or value not in ids["evidence"] for value in values):
            raise ValueError("Unknown evidence reference")

    evidence_refs(script["publicEvidence"])
    for item in script["evidence"]:
        if item.get("kind", "material") not in {"material", "testimony"}:
            raise ValueError("Unknown evidence kind")
        for key in ("title", "summary", "detail"):
            if not isinstance(item[key], str) or not item[key].strip():
                raise ValueError(f"Invalid evidence {key}")
    for item in script["timeline"]:
        for key in ("time", "title", "detail"):
            if not isinstance(item[key], str) or not item[key].strip():
                raise ValueError(f"Invalid timeline {key}")
        if type(item["unlocked_by_default"]) is not bool:
            raise ValueError("Invalid timeline visibility")
    if "revealTimeline" in script:
        events = script["revealTimeline"]
        if not isinstance(events, list) or not events:
            raise ValueError("Invalid revealTimeline")
        for event in events:
            if not isinstance(event, dict) or any(
                not isinstance(event.get(key), str) or not event[key].strip()
                for key in ("time", "title", "detail")
            ):
                raise ValueError("Invalid revealTimeline event")
    for location in script["locations"]:
        for key in ("name", "description"):
            if not isinstance(location[key], str) or not location[key].strip():
                raise ValueError(f"Invalid location {key}")
        evidence_refs(location["evidence"])
    for npc in script["npcs"]:
        for key in ("name", "role", "public_profile", "private_secret", "strategy"):
            if not isinstance(npc[key], str) or not npc[key].strip():
                raise ValueError(f"Invalid role {key}")
        if npc["initial_emotion"] not in {"冷静", "烦躁", "戒备", "紧绷", "防守", "松动", "配合", "慌张"}:
            raise ValueError("Invalid initial emotion")
        if not isinstance(npc["facts"], list) or not npc["facts"] or any(not isinstance(fact, str) for fact in npc["facts"]):
            raise ValueError("Invalid facts")
        book = npc["book"]
        if not isinstance(book["intro"], str) or not book["intro"].strip():
            raise ValueError("Invalid book intro")
        if "approach" in book and (not isinstance(book["approach"], str) or not book["approach"].strip()):
            raise ValueError("Invalid book approach")
        evidence_refs(book["starting"])
        evidence_refs(book["search"])
        if set(book["relationships"]) != ids["npcs"] - {npc["id"]}:
            raise ValueError("Relationships must describe every other role")
        if any(not isinstance(value, str) for value in book["relationships"].values()):
            raise ValueError("Invalid relationship")
        if not isinstance(book["goals"], list) or not book["goals"]:
            raise ValueError("Missing personal goals")
        for goal in book["goals"]:
            if not isinstance(goal["title"], str) or not goal["title"].strip():
                raise ValueError("Invalid goal title")
            if goal.get("type") == "narrative":
                if "condition" in goal:
                    raise ValueError("Narrative goals cannot have automated conditions")
            else:
                validate_condition(goal.get("condition"), ids["evidence"], ids["npcs"])
    for location in script["locations"]:
        if "phases" in location:
            phases = {phase["id"] for phase in script["mode"]["phases"] if "search" in phase["actions"]}
            if (not isinstance(location["phases"], list) or not location["phases"]
                    or any(p not in phases for p in location["phases"])):
                raise ValueError("Unknown location search phase")
    validate_followups(script, ids)
    if "killerChallenge" in script:
        validate_challenge(script)


def validate_followups(script: dict[str, Any], ids: dict[str, set[str]]) -> None:
    followups = script.get("followups", [])
    if not isinstance(followups, list):
        raise ValueError("Invalid followups")
    seen = set()
    for item in followups:
        if (not isinstance(item, dict) or set(item) != {"id", "whenPublic", "locationId", "npcIds"}
                or not isinstance(item["id"], str) or not item["id"] or item["id"] in seen):
            raise ValueError("Invalid or duplicate followup")
        seen.add(item["id"])
        for field, valid in (("whenPublic", ids["evidence"]), ("npcIds", ids["npcs"])):
            values = item[field]
            if (not isinstance(values, list) or not values or any(not isinstance(v, str) or v not in valid for v in values)
                    or len(values) != len(set(values))):
                raise ValueError(f"Invalid followup {field}")
        if item["locationId"] not in ids["locations"]:
            raise ValueError("Unknown followup location")
        location = next(loc for loc in script["locations"] if loc["id"] == item["locationId"])
        phases = [p for p in script["mode"]["phases"]
                  if "discuss" in p["actions"] and ("phases" not in location or p["id"] in location["phases"])]
        if not location["evidence"] or not phases:
            raise ValueError("Followup needs evidence and an open discussion phase")


def validate_challenge(script: dict[str, Any]) -> None:
    challenge = script["killerChallenge"]
    if (not isinstance(challenge, dict) or set(challenge) != {"id", "title", "briefing", "choices", "branches"}
            or any(not isinstance(challenge[k], str) or not challenge[k].strip() for k in ("id", "title"))):
        raise ValueError("Invalid killerChallenge")
    if any(p["kind"] == "preparation" or p["id"] == "preparation" for p in script["mode"]["phases"]):
        raise ValueError("Challenge preparation is inserted by the engine")
    briefing = challenge["briefing"]
    player_fields = {"intro", "secret", "facts", "approach", "relationships"}
    if (not isinstance(briefing, dict) or set(briefing) != {"opening", "player"}
            or not isinstance(briefing["opening"], str) or not briefing["opening"].strip()
            or not isinstance(briefing["player"], dict) or set(briefing["player"]) != player_fields):
        raise ValueError("Challenge needs a complete pre-incident briefing")
    player = briefing["player"]
    if any(not isinstance(player[k], str) or not player[k].strip() for k in ("intro", "secret", "approach")):
        raise ValueError("Invalid pre-incident player")
    if (not isinstance(player["facts"], list) or not player["facts"]
            or any(not isinstance(f, str) or not f.strip() for f in player["facts"])):
        raise ValueError("Invalid pre-incident facts")
    others = {p["id"] for p in script["npcs"]} - {script["killer"]}
    if (not isinstance(player["relationships"], dict) or set(player["relationships"]) != others
            or any(not isinstance(v, str) or not v.strip() for v in player["relationships"].values())):
        raise ValueError("Invalid pre-incident relationships")
    choices, branches = challenge["choices"], challenge["branches"]
    if not isinstance(choices, list) or len(choices) < 2 or not isinstance(branches, dict) or not branches:
        raise ValueError("Challenge needs choices and authored branches")
    seen, used = set(), set()
    for choice in choices:
        if (not isinstance(choice, dict) or set(choice) != {"id", "title", "summary", "branchId"}
                or any(not isinstance(choice[k], str) or not choice[k].strip() for k in choice)
                or choice["id"] in seen or choice["branchId"] not in set(branches) | {"original"}):
            raise ValueError("Invalid challenge choice")
        seen.add(choice["id"])
        used.add(choice["branchId"])
    if set(branches) != used - {"original"} or "original" in branches:
        raise ValueError("Challenge branches must be used and cannot shadow original")
    for branch_id, branch in branches.items():
        if (not isinstance(branch, dict) or set(branch) != {"case", "design"}
                or not isinstance(branch["case"], dict) or set(branch["case"]) != BRANCH_FIELDS):
            raise ValueError(f"Branch {branch_id} needs a complete case, not patches")
        candidate = branch_case(script, next(c["id"] for c in choices if c["branchId"] == branch_id))
        candidate.pop("killerChallenge")
        validate_script(candidate)
        if (candidate["killer"] != script["killer"] or candidate["victim"] != script["victim"]
                or [(p["id"], p["name"], p["role"]) for p in candidate["npcs"]] !=
                   [(p["id"], p["name"], p["role"]) for p in script["npcs"]]
                or [(p["id"], p["kind"], p["actions"]) for p in candidate["mode"]["phases"]] !=
                   [(p["id"], p["kind"], p["actions"]) for p in script["mode"]["phases"]]):
            raise ValueError("Branches must preserve seats, culprit and phase contract")
        design = branch["design"]
        if (not isinstance(design, dict) or set(design) != {"candidate", "counterstrategy", "counterEvidence"}
                or any(not isinstance(design[k], str) or not design[k].strip()
                       for k in ("candidate", "counterstrategy"))):
            raise ValueError("Branch needs candidate and counterstrategy")
        counters = design["counterEvidence"]
        locations = {loc["id"]: set(loc["evidence"]) for loc in candidate["locations"]}
        obtainable = set().union(*(locations[f["locationId"]] for f in candidate.get("followups", [])
                                  if any(n != candidate["killer"] for n in f["npcIds"])))
        for npc in candidate["npcs"]:
            if npc["id"] != candidate["killer"]:
                obtainable.update(npc["book"]["starting"])
                if any(p.get("distributeSearch") for p in candidate["mode"]["phases"]):
                    obtainable.update(npc["book"]["search"])
        for phase in candidate["mode"]["phases"]:
            obtainable.update(phase.get("publicEvidence", []))
            for role_id, values in phase.get("privateEvidence", {}).items():
                if role_id != candidate["killer"]:
                    obtainable.update(values)
        if not isinstance(counters, list) or not counters or any(e not in obtainable for e in counters):
            raise ValueError("Counterstrategy needs an actual NPC acquisition path")


def load_scripts() -> dict[str, dict[str, Any]]:
    scripts = {}
    for path in sorted(SCRIPT_DIR.glob("*.json")):
        try:
            script = json.loads(path.read_text(encoding="utf-8"))
            validate_script(script)
            if script["id"] in scripts:
                raise ValueError("Duplicate script ID")
            scripts[script["id"]] = script
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Invalid script {path.name}: {exc}") from exc
    if DEFAULT_SCRIPT_ID not in scripts:
        raise ValueError("Default script not found")
    return scripts
