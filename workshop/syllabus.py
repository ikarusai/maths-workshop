"""Resolve explicit qualifications conservatively. P1 by itself is ambiguous."""

import re

from .catalog import load, normalize, topic_for

BOARD = {"edexcel", "pearson", "pearson edexcel"}
IAL = {
    "ial",
    "ias",
    "international a level",
    "international as level",
    "international advanced level",
    "international advanced subsidiary",
    "international as/a level",
    "international a levels",
    "edexcel international a level",
    "edexcel ial",
    "yma01",
    "xma01",
}
UK = {"uk a level", "uk as", "uk as level", "uk", "gce", "9ma0", "8ma0", "gce a level", "uk gce"}
PURE1 = {"p1", "pure 1", "pure mathematics 1"}


def route(board="", qualification="", unit=""):
    board, qualification, unit = map(normalize, (board, qualification, unit))
    code = bool(re.fullmatch(r"wma11(?:/01[ar]?)?", unit))
    if board in {"edexcel ial", "pearson edexcel ial"}:
        board = "edexcel"
        if not qualification:
            qualification = "ial"
    label = " · ".join(x for x in (board, qualification, unit) if x) or "general maths"
    if board and board not in BOARD:
        scope = "other-syllabus"
    elif qualification in UK or qualification in {"a level", "as level"}:
        scope = "clarify" if qualification in {"a level", "as level"} else "other-syllabus"
    elif qualification and qualification not in IAL:
        scope = "other-syllabus"
    elif code or (board in BOARD and qualification in IAL and unit in PURE1):
        scope = "checked-p1"
    elif board in BOARD and qualification in IAL and not unit:
        scope = "named-syllabus"
    elif unit and unit not in PURE1:
        scope = "other-syllabus"
    elif board or qualification or unit:
        scope = "clarify"
    else:
        scope = "general"
    result = {"scope": scope, "requested": label}
    if scope == "checked-p1":
        result.update(pack=load("p1")["id"], authority=load("p1")["authority"])
    elif scope == "clarify":
        result["note"] = (
            "Teach the maths now. For exam alignment, confirm board, international or national qualification, and unit."
        )
    elif scope == "other-syllabus":
        result["note"] = (
            "Use the named board's official specification for alignment. This distribution has no checked pack for that selection."
        )
    if scope != "checked-p1":
        official = None
        if board in BOARD and qualification in IAL:
            official = "pearson-p1"
        elif board in BOARD and qualification in UK:
            official = "pearson-uk"
        elif board in {"cambridge", "cie", "caie"} and qualification in IAL | {"9709", "a level"}:
            official = "cambridge"
        elif board == "aqa" and qualification in UK | {"7357", "a level"}:
            official = "aqa"
        if official:
            source = next(r for r in load("sources")["records"] if r["id"] == official)
            result["authority"] = source["url"].split("#")[0]
    return result


def topic_map(board="", qualification="", unit=""):
    syllabus = route(board, qualification, unit)
    return {
        "syllabus": syllabus,
        "topics": [
            {
                "id": t["id"],
                "title": t["title"],
                "area": t["area"],
                "level": t["level"],
                "checked_reference": t["reference"] if syllabus["scope"] == "checked-p1" else None,
            }
            for t in load("topics")
        ],
    }


def lesson(topic, **context):
    t = topic_for(topic)
    if not t:
        return {
            "mode": "learn",
            "delivery": "conversation",
            "syllabus": route(**context),
            "next": "Teach the student's stated question directly using the Learn format. There is no offline example for this topic.",
        }
    return {
        "mode": "learn",
        "topic": t["title"],
        "syllabus": route(**context),
        "explanation": t["idea"],
        "example": {
            "question": t["example"],
            "steps": [{"work": s["line"], "why": s["why"]} for s in t["steps"]],
            **({"diagram": "data/" + t["diagram"]} if "diagram" in t else {}),
        },
        "common_mistake": t["mistake"],
        "try": t["try"],
    }


def unstuck(topic, steps, full=False):
    from .checker import check

    t = topic_for(topic)
    if not t:
        return {
            "mode": "unstuck",
            "delivery": "conversation",
            "next": "Read the student's actual problem and working. Check the first uncertain inference before giving one hint.",
        }
    if full:
        return {"question": t["example"], "working": lesson(topic)["example"]["steps"]}
    for i, submitted in enumerate(steps):
        if i >= len(t["steps"]):
            return {
                "status": "different-method",
                "next": "Compare the additional step with the original question in conversation.",
            }
        stage = t["steps"][i]
        expression = submitted
        if "=" in submitted:
            lhs, rhs = submitted.split("=", 1)
            normalized = lhs.lower().replace(" ", "").replace("′", "'")
            if normalized in stage.get("lhs", []):
                expression = rhs.strip()
        result = check(stage["check"], expression)
        if result["verdict"] != "correct":
            return {
                "status": "first-error" if result["verdict"] == "incorrect" else "needs-review",
                "line": i + 1,
                "checkpoint": stage["label"],
                "student_line": submitted,
                "reason": result["reason"],
                "hint": stage["hint"],
            }
    if len(steps) == len(t["steps"]):
        return {
            "status": "complete",
            "note": "Each named checkpoint agrees with the worked example.",
        }
    index = len(steps)
    return {
        "status": "next-step",
        "checkpoint": t["steps"][index]["label"],
        "hint": t["steps"][index]["hint"],
    }
