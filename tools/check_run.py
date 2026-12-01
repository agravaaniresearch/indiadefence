#!/usr/bin/env python3
"""Check a collector run: python3 tools/check_run.py FILE [FILE ...]. Standard library only."""
import json, re, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "schema/run.schema.json").read_text(encoding="utf-8"))
IST = timezone(timedelta(hours=5, minutes=30))
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool, "null": type(None)}
MAX_DAYS = {"daily": 2, "backfill": 31}

def shape(value, rule, path, errors):
    """Validate the subset of JSON Schema that run.schema.json uses."""
    kinds = rule["type"] if isinstance(rule["type"], list) else [rule["type"]]
    if not any(type(value) is TYPES[k] for k in kinds):
        errors.append(f"{path}: expected {' or '.join(kinds)}")
        return
    if "enum" in rule and value not in rule["enum"]:
        errors.append(f"{path}: {value!r} is not an allowed value")
    if value is None:
        return
    if isinstance(value, str):
        if len(value.strip()) < rule.get("minLength", 0):
            errors.append(f"{path}: is empty")
        if "pattern" in rule and not re.fullmatch(rule["pattern"], value):
            errors.append(f"{path}: bad format")
    elif isinstance(value, dict):
        for key in rule["required"]:
            if key not in value:
                errors.append(f"{path}.{key}: missing")
        for key, sub in value.items():
            if key in rule["properties"]:
                shape(sub, rule["properties"][key], f"{path}.{key}", errors)
            else:
                errors.append(f"{path}.{key}: unknown field")
    elif isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            errors.append(f"{path}: needs at least {rule['minItems']} entry")
        for i, sub in enumerate(value):
            shape(sub, rule["items"], f"{path}[{i}]", errors)
    elif isinstance(value, int) and value < rule.get("minimum", value):
        errors.append(f"{path}: below minimum")

def check(run, seen=None):
    """Return (errors, warnings). `seen` maps post_id to the file that already holds it."""
    errors, warnings, seen = [], [], dict(seen or {})
    shape(run, SCHEMA, "run", errors)
    if errors:
        return errors, warnings
    try:
        start, end = date.fromisoformat(run["window_start"]), date.fromisoformat(run["window_end"])
    except ValueError:
        return ["window dates must be YYYY-MM-DD"], warnings
    days = (end - start).days + 1
    if not 1 <= days <= MAX_DAYS[run["mode"]]:
        errors.append(f"a {run['mode']} window must cover 1 to {MAX_DAYS[run['mode']]} days, not {days}")
    for b in run["batches"]:
        if b["capped"]:
            warnings.append(f"batch {b['name']}: result cap reached, so posts may be missing")
    for i, item in enumerate(run["items"]):
        def bad(message):
            errors.append(f"items[{i}] ({item['post_id']}): {message}")
        if item["url"] != f"https://x.com/{item['handle']}/status/{item['post_id']}":
            bad("url must be https://x.com/<handle>/status/<post_id>")
        try:
            posted = datetime.fromisoformat(item["posted_at"].replace("Z", "+00:00"))
            if posted.tzinfo is None:
                bad("posted_at needs a time zone")
            elif not start <= posted.astimezone(IST).date() <= end:
                bad("posted_at is outside the window (IST dates)")
        except ValueError:
            bad("posted_at is not an ISO 8601 time")
        if item["post_id"] in seen:
            bad(f"duplicate of a post in {seen[item['post_id']]}")
        seen[item["post_id"]] = "this run"
        if item["proposed_layer"] == "L2" and not item["gap_or_flag"]:
            bad("L2 needs a gap_or_flag")
        if item["proposed_cost"] == "C1" and not (item["gap_or_flag"] or item["wording_change"]
                                                  or item["port_visit"] or item["denominator_only"]):
            bad("C1 is kept only for a gap or flag, a wording change, a port visit or the denominator")
        if item["startup"] and not item["startup"]["idex_selected"]:
            bad("a start-up is featured only if selected under iDEX")
        if item["denominator_only"] and item["service_lead"] not in ("Army", "Air Force"):
            bad("denominator_only applies to Army or Air Force items")
        if re.search(r"data cent(re|er)", item["text"], re.I):
            warnings.append(f"items[{i}]: mentions a data centre; confirm the item stands without it")
    return errors, warnings

def main(paths):
    if not paths:
        print(__doc__)
        return 2
    targets = {Path(p).resolve() for p in paths}
    seen = {}
    for old in sorted([*ROOT.glob("runs/*.json"), *ROOT.glob("backfill/*.json")]):
        if old.resolve() in targets:
            continue
        try:
            for item in json.loads(old.read_text(encoding="utf-8"))["items"]:
                seen[str(item["post_id"])] = old.name
        except (ValueError, KeyError, TypeError):
            print(f"WARN  cannot read {old.name} for duplicate checking")
    failed = False
    for p in paths:
        try:
            run = json.loads(Path(p).read_text(encoding="utf-8"))
            errors, warnings = check(run, seen)
        except (OSError, ValueError) as exc:
            errors, warnings, run = [str(exc)], [], None
        for w in warnings:
            print(f"WARN  {p}: {w}")
        for e in errors:
            print(f"FAIL  {p}: {e}")
        if errors:
            failed = True
        else:
            for item in run["items"]:
                seen[item["post_id"]] = Path(p).name
            west = sum(x["theatre"] == "W" for x in run["items"])
            print(f"OK    {p}: {len(run['items'])} items, {west} western control")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
