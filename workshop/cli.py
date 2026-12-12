"""Terminal and structured entry points for the same tutor."""

import argparse
import json
import sqlite3
import sys

from . import practice
from .checker import check
from .resources import search
from .syllabus import lesson, route, topic_map, unstuck

DEFAULT = ".maths-workshop/session.sqlite3"
CONTEXT = ("board", "qualification", "unit")
FIND = (*CONTEXT, "topic", "year", "session", "paper_code", "question", "kind", "live")
FIELDS = {
    "map": ((), CONTEXT),
    "route": ((), CONTEXT),
    "learn": (("topic",), CONTEXT),
    "unstuck": (("topic",), ("steps", "full")),
    "practice": (("topic",), CONTEXT),
    "answer": (("attempt", "answer"), ()),
    "reveal": (("attempt",), ()),
    "solution": (("attempt",), ()),
    "follow-up": (("attempt",), ()),
    "resources": ((), FIND),
    "demo": ((), ()),
}


def dispatch(action, args, state=DEFAULT):
    if not isinstance(action, str) or action not in FIELDS or not isinstance(args, dict):
        raise ValueError("Choose a known action and supply an argument object.")
    required, optional = FIELDS[action]
    if set(args) - set((*required, *optional)) or not set(required) <= set(args):
        raise ValueError(f"Unexpected or missing argument for {action}.")
    for name, value in args.items():
        if name in {"full", "live"}:
            valid = type(value) is bool
        elif name == "steps":
            valid = (
                isinstance(value, list)
                and len(value) <= 30
                and all(isinstance(v, str) and len(v) <= 300 for v in value)
            )
        elif name == "year":
            valid = type(value) is int and 1900 <= value <= 2199
        else:
            valid = isinstance(value, str) and len(value) <= 1000
        if not valid:
            raise ValueError(f"Invalid {name} argument.")
    if action == "map":
        return topic_map(**args)
    if action == "route":
        return route(**args)
    if action == "learn":
        return lesson(**args)
    if action == "unstuck":
        return unstuck(args["topic"], args.get("steps", []), args.get("full", False))
    if action == "practice":
        return practice.start(state, **args)
    if action in {"answer", "solution", "reveal", "follow-up"}:
        return practice.handle(state, action, **args)
    if action == "resources":
        return search(**args)
    return demo()


def demo():
    criterion = {"kind": "interval", "value": "[3,8]", "verify": "Test both boundary roots."}
    wrong = "(3,8)"
    result = check(criterion, wrong)
    return {
        "scenario": "A student excludes both boundary roots. These examples are reserved for the demo.",
        "question": "For which x is x² − 11x + 24 non-positive?",
        "student_answer": wrong,
        "feedback": result["reason"],
        "worked": [
            "Factor as (x − 3)(x − 8). The product is negative between 3 and 8.",
            "Non-positive includes zero at both boundaries, giving [3,8].",
        ],
        "independent_follow_up": "At which two inputs does (x − 6)² reach a height of 25?",
        "mark_basis": "Original practice with an exact final-answer check.",
    }


def read_request():
    raw = sys.stdin.buffer.read(16385)
    if len(raw) > 16384:
        raise ValueError("Structured request exceeds 16 KiB.")
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {"action", "args"}:
        raise ValueError("Use an object containing action and args.")
    return data


def main(argv=None, structured=False):
    parser = argparse.ArgumentParser(
        prog="maths-workshop",
        description="General maths tutoring and local Edexcel IAL Pure 1 practice.",
    )
    parser.add_argument("--state", default=DEFAULT, help="Local single-learner practice database")
    if not structured:
        sub = parser.add_subparsers(dest="action", required=True)
        for action, (required, optional) in FIELDS.items():
            cmd = sub.add_parser(action)
            for field in (*required, *optional):
                flag = "--" + field.replace("_", "-")
                if field == "steps":
                    cmd.add_argument(
                        "--step", dest="steps", action="append", default=argparse.SUPPRESS
                    )
                elif field in {"full", "live"}:
                    cmd.add_argument(flag, action="store_true", default=argparse.SUPPRESS)
                else:
                    cmd.add_argument(
                        flag,
                        required=field in required,
                        type=int if field == "year" else str,
                        default=argparse.SUPPRESS,
                    )
    options = vars(parser.parse_args(argv))
    state = options.pop("state")
    try:
        if structured:
            data = read_request()
            result = dispatch(data["action"], data["args"], state)
        else:
            action = options.pop("action")
            result = dispatch(action, options, state)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(2, f"Maths Workshop: {exc}\n")
