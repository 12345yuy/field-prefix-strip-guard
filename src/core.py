"""Pure functions: strip a field value prefix only when it exactly equals
the control's accessible name, then require exact match. Fail closed."""

SEPARATORS = (":", " ", "-", "|")


def strip_accessible_prefix(accessible_name, value):
    name = (accessible_name or "").strip()
    text = (value or "").strip()
    if not name or not text:
        return {"stripped": False, "value": text, "reason": "no_prefix"}
    if text == name:
        return {"stripped": True, "value": "", "reason": "exact_name_prefix"}
    if text.startswith(name):
        rest = text[len(name):]
        if rest and rest[0] in SEPARATORS:
            # Eat optional spaces, exactly one separator, optional spaces.
            # Anything beyond that is data, even if it starts with '-'.
            tail = rest.lstrip(" ")
            if tail and tail[0] in (":", "-", "|"):
                tail = tail[1:]
            cleaned = tail.strip()
            return {"stripped": True, "value": cleaned,
                    "reason": "exact_name_prefix"}
    return {"stripped": False, "value": text, "reason": "no_prefix"}


def validate_field(accessible_name, raw_value, expected):
    exp = (expected or "").strip()
    raw = (raw_value or "").strip()
    if not exp:
        return {"verdict": "missing_expected", "normalized": raw,
                "stripped": False,
                "reasons": ["expected value missing; failing closed"]}
    result = strip_accessible_prefix(accessible_name, raw)
    normalized = result["value"]
    if result["stripped"] and not normalized:
        verdict = "empty_after_strip"
    elif normalized == exp:
        verdict = "stripped_exact_match" if result["stripped"] else "exact_match"
    else:
        verdict = "mismatch"
    return {"verdict": verdict, "normalized": normalized,
            "stripped": result["stripped"],
            "reasons": [result["reason"]]}


def validate_fields(fields):
    if not fields:
        return {"verdict": "inconclusive", "total": 0, "matched": 0,
                "failed": 0, "results": []}
    results = []
    for field in fields:
        item = validate_field(field.get("name", ""), field.get("value", ""),
                              field.get("expected", ""))
        item["name"] = field.get("name", "")
        results.append(item)
    matched = sum(1 for r in results
                  if r["verdict"] in ("exact_match", "stripped_exact_match"))
    failed = len(results) - matched
    return {"verdict": "all_exact" if failed == 0 else "has_mismatch",
            "total": len(results), "matched": matched, "failed": failed,
            "results": results}


def summarize(result):
    return "verdict={} matched={}/{}".format(
        result.get("verdict"), result.get("matched", 0), result.get("total", 0))
