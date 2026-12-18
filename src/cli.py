#!/usr/bin/env python3
"""CLI wrapper. IO only; logic lives in src/core.py."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.core import summarize, validate_field, validate_fields  # noqa: E402


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", help="JSON list of {name, value, expected}")
    parser.add_argument("--name", default="")
    parser.add_argument("--value", default="")
    parser.add_argument("--expected", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if args.input:
        with open(args.input, encoding="utf-8") as fh:
            fields = json.load(fh)
        result = validate_fields(fields)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(summarize(result))
            for item in result["results"]:
                print("{}: {}".format(item["name"], item["verdict"]))
        if result["verdict"] == "all_exact":
            return 0
        if result["verdict"] == "inconclusive":
            return 2
        if any(r["verdict"] == "missing_expected" for r in result["results"]):
            return 2
        return 1

    result = validate_field(args.name, args.value, args.expected)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("verdict={} normalized={}".format(result["verdict"],
                                                result["normalized"]))
    if result["verdict"] in ("exact_match", "stripped_exact_match"):
        return 0
    if result["verdict"] == "missing_expected":
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
