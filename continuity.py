"""Offline continuity checks for structured film and storyboard plans."""
import argparse
import json
import math
import sys
from pathlib import Path


def validate(plan):
    """Return deterministic diagnostics; no network calls or model dependencies."""
    findings = []

    def issue(code, path, message, severity="error"):
        findings.append(dict(severity=severity, code=code, path=path, message=message))

    def nonempty(value):
        return isinstance(value, str) and bool(value.strip())

    def duration(value):
        return (type(value) in (int, float) and math.isfinite(value) and value > 0)

    if not isinstance(plan, dict):
        issue("INVALID_PLAN", "$", "Expected a JSON object.")
        return findings
    if type(plan.get("schema_version")) is not int or plan["schema_version"] != 1:
        issue("SCHEMA_VERSION", "schema_version", "Expected schema version 1.")
    characters = plan.get("characters")
    if not isinstance(characters, dict) or not characters:
        issue("INVALID_CHARACTERS", "characters", "Provide a nonempty character registry.")
        characters = {}
    registry = {}
    for key, character in characters.items():
        path = f"characters.{key}"
        if not nonempty(key) or not isinstance(character, dict):
            issue("INVALID_CHARACTER", path, "Expected a character ID and an object.")
            continue
        locked = character.get("locked_traits", {})
        if not isinstance(locked, dict) or any(not nonempty(k) or not nonempty(v) for k, v in locked.items()):
            issue("INVALID_TRAITS", path + ".locked_traits", "Use nonempty string keys and values.")
            continue
        registry[key] = locked

    scenes = plan.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        issue("INVALID_SCENES", "scenes", "Provide at least one scene.")
        return findings
    scene_ids = set()
    total = 0
    all_durations_valid = True
    for i, scene in enumerate(scenes):
        path = f"scenes[{i}]"
        if not isinstance(scene, dict):
            issue("INVALID_SCENE", path, "Expected a scene object.")
            all_durations_valid = False
            continue
        sid = scene.get("id")
        if not nonempty(sid):
            issue("INVALID_SCENE_ID", path + ".id", "Provide a nonempty scene ID.")
        elif sid in scene_ids:
            issue("DUPLICATE_SCENE", path + ".id", f"Repeated scene ID: {sid}.")
        else:
            scene_ids.add(sid)
        seconds = scene.get("duration_seconds")
        if duration(seconds):
            total += seconds
        else:
            issue("INVALID_DURATION", path + ".duration_seconds", "Expected a positive finite number.")
            all_durations_valid = False
        cast = scene.get("cast")
        if not isinstance(cast, list):
            issue("INVALID_CAST", path + ".cast", "Expected a list, which may be empty.")
            continue
        seen = set()
        for j, member in enumerate(cast):
            cp = f"{path}.cast[{j}]"
            if not isinstance(member, dict) or not nonempty(member.get("character_id")):
                issue("INVALID_CAST_ENTRY", cp, "Provide a character_id.")
                continue
            cid = member["character_id"]
            if cid in seen:
                issue("DUPLICATE_CAST", cp, f"Repeated character: {cid}.")
            seen.add(cid)
            if cid not in registry:
                issue("UNKNOWN_CHARACTER", cp + ".character_id", f"Unregistered character: {cid}.")
                continue
            observed = member.get("observed_traits", {})
            if not isinstance(observed, dict) or any(not nonempty(k) or not nonempty(v) for k, v in observed.items()):
                issue("INVALID_OBSERVATIONS", cp + ".observed_traits", "Use nonempty string keys and values.")
                continue
            for trait, expected in registry[cid].items():
                if trait not in observed:
                    issue("UNVERIFIED_TRAIT", cp + ".observed_traits." + trait, f"No observation for {cid}'s {trait}.", "warning")
                elif observed[trait] != expected:
                    issue("CONTINUITY_MISMATCH", cp + ".observed_traits." + trait,
                          f"{cid}: expected {expected!r}, observed {observed[trait]!r}.")
    limits = plan.get("runtime_seconds")
    if limits is not None:
        if not isinstance(limits, dict) or not duration(limits.get("min")) or not duration(limits.get("max")) or limits["min"] > limits["max"]:
            issue("INVALID_RUNTIME_RANGE", "runtime_seconds", "Use positive min and max with min <= max.")
        elif all_durations_valid and not limits["min"] <= total <= limits["max"]:
            issue("RUNTIME_OUT_OF_RANGE", "scenes", f"Planned runtime {total:g}s is outside {limits['min']:g}-{limits['max']:g}s.")
    return findings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="JSON production plan")
    parser.add_argument("--json", action="store_true", help="Print structured diagnostics")
    parser.add_argument("--strict", action="store_true", help="Fail on warnings as well as errors")
    args = parser.parse_args(argv)
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Cannot load plan: {exc}", file=sys.stderr)
        return 2
    findings = validate(plan)
    if args.json:
        print(json.dumps(findings, indent=2, ensure_ascii=False))
    else:
        for f in findings:
            print(f"{f['severity'].upper()} {f['code']} {f['path']}: {f['message']}")
        print(f"{sum(f['severity'] == 'error' for f in findings)} error(s), {sum(f['severity'] == 'warning' for f in findings)} warning(s)")
    return int(any(f['severity'] == 'error' or args.strict for f in findings))


if __name__ == "__main__":
    sys.exit(main())
