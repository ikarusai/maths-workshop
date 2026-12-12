"""A single-learner local practice session. Only a closed item exposes its working."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from .catalog import load, topic_for
from .checker import check
from .syllabus import route
from .templates import items


@contextmanager
def session(path):
    file = Path(path).expanduser()
    file.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(file, timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS draws (
                   id TEXT PRIMARY KEY, item TEXT NOT NULL UNIQUE, status TEXT NOT NULL,
                   predecessor TEXT UNIQUE)""")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def public_question(row):
    item = items()[row["item"]]
    first_section = item["specification"].split(",")[0]
    if first_section.startswith(("4.", "5.")):
        page = 22
    elif first_section.startswith(("2.", "3.")) or first_section in {"1.11", "1.12"}:
        page = 21
    else:
        page = 20
    return {
        "attempt": row["id"],
        "pack": load("p1")["id"],
        "topic": item["topic"],
        "question": item["question"],
        "syllabus_reference": "P1.3 §" + item["specification"],
        "source": load("p1")["authority"].split("#")[0] + f"#page={page}",
    }


def draw(db, topic, predecessor=None):
    used = {row["item"] for row in db.execute("SELECT item FROM draws")}
    choices = [i for i in items().values() if i["topic"] == topic and i["id"] not in used]
    if not choices:
        raise ValueError("No unused item remains for this topic in this session.")
    previous = items()[predecessor["item"]]["template"] if predecessor else None
    selected = next((i for i in choices if i["template"] != previous), choices[0])
    key = str(uuid4())
    db.execute(
        "INSERT INTO draws VALUES (?,?,?,?)",
        (key, selected["id"], "open", predecessor["id"] if predecessor else None),
    )
    return public_question({"id": key, "item": selected["id"]})


def start(path, topic, board="", qualification="", unit=""):
    context = (
        route(board, qualification, unit)
        if any((board, qualification, unit))
        else route(unit="WMA11")
    )
    if context["scope"] != "checked-p1":
        return {
            "available": False,
            "syllabus": context,
            "next": "Use a conversational original question for the requested syllabus.",
        }
    subject = topic_for(topic)
    if not subject or not subject["reference"]:
        return {
            "available": False,
            "syllabus": context,
            "next": "This topic has no checked P1 items. Continue conversationally.",
        }
    with session(path) as db:
        active = db.execute("SELECT * FROM draws WHERE status='open'").fetchone()
        if active:
            if items()[active["item"]]["topic"] != subject["id"]:
                raise ValueError(
                    "A different topic already has an open question. Answer it or explicitly reveal it first."
                )
            return public_question(active)
        return draw(db, subject["id"])


def handle(path, action, attempt, answer=None):
    with session(path) as db:
        row = db.execute("SELECT * FROM draws WHERE id=?", (attempt,)).fetchone()
        if not row:
            raise ValueError("Unknown attempt for this session.")
        item = items()[row["item"]]
        status = row["status"]
        if action == "follow-up":
            if status == "open":
                raise ValueError(
                    "Try or explicitly reveal the current question before requesting a follow-up."
                )
            child = db.execute("SELECT * FROM draws WHERE predecessor=?", (attempt,)).fetchone()
            if child:
                if child["status"] != "open":
                    raise ValueError(
                        "This follow-up was completed. Request the next one from its own attempt."
                    )
                return public_question(child)
            if db.execute("SELECT 1 FROM draws WHERE status='open'").fetchone():
                raise ValueError("Another question is open. Finish it first.")
            return draw(db, item["topic"], row)
        result = {}
        if action == "answer":
            if status != "open":
                raise ValueError("This attempt has already closed.")
            result = check(item["check"], answer)
            if result["verdict"] == "unverified":
                return {
                    **result,
                    "open": True,
                    "next": "Try the stated format or explicitly request a reveal.",
                }
            status = result["verdict"]
        elif action == "reveal" and status == "open":
            status = "revealed"
        elif action == "solution" and status == "open":
            raise ValueError(
                "The solution is hidden. Submit an attempt or explicitly request reveal."
            )
        elif action not in {"solution", "reveal"}:
            raise ValueError("Unknown practice operation.")
        if status != row["status"]:
            db.execute("UPDATE draws SET status=? WHERE id=?", (status, attempt))
        return {
            "attempt": attempt,
            "status": status,
            **result,
            "working": item["working"],
            "mark_basis": "Original practice. The checker reports answer agreement only. An official mark requires a matching official scheme.",
            "next": "Request follow-up for an independent unused question on this topic.",
        }
