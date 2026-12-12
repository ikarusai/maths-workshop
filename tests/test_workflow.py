import json
import tempfile
import unittest
from pathlib import Path

from workshop import practice
from workshop.catalog import load
from workshop.cli import dispatch
from workshop.templates import items

ROOT = Path(__file__).resolve().parents[1]


class SessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.file = Path(temp.name) / "learner.sqlite3"

    def call(self, action, **args):
        return dispatch(action, args, self.file)

    def test_hiding_reveal_followup_and_replay(self):
        first = self.call("practice", topic="graphs")
        self.assertEqual(
            set(first), {"attempt", "pack", "topic", "question", "source", "syllabus_reference"}
        )
        self.assertEqual(first, self.call("practice", topic="graphs"))
        for action in ("solution", "follow-up"):
            with self.assertRaises(ValueError):
                self.call(action, attempt=first["attempt"])
        with self.assertRaises(ValueError):
            self.call("solution", attempt="nonexistent")
        no_attempt = self.call("answer", attempt=first["attempt"], answer="")
        self.assertTrue(no_attempt["open"])
        self.assertNotIn("working", no_attempt)
        revealed = self.call("reveal", attempt=first["attempt"])
        self.assertEqual(revealed["status"], "revealed")
        self.assertTrue(revealed["working"])
        with self.assertRaises(ValueError):
            self.call("answer", attempt=first["attempt"], answer="42")
        follow = self.call("follow-up", attempt=first["attempt"])
        self.assertNotEqual(follow["question"], first["question"])
        self.assertEqual(follow, self.call("follow-up", attempt=first["attempt"]))
        self.assertNotIn("working", follow)

    def test_incorrect_attempt_releases_working_and_does_not_award_marks(self):
        request = self.call("practice", topic="quadratics", unit="WMA11")
        result = self.call("answer", attempt=request["attempt"], answer="(-3/2,5)")
        self.assertEqual(result["status"], "incorrect")
        self.assertIn("official mark", result["mark_basis"])
        self.assertTrue(self.call("solution", attempt=request["attempt"])["working"])
        self.assertTrue(self.call("follow-up", attempt=request["attempt"])["question"])

    def test_every_live_item_via_normal_session_is_unique_and_gradable(self):
        for topic in ["algebra", "graphs", "trigonometry", "differentiation", "integration"]:
            seen = set()
            for _ in range(5):
                issued = self.call("practice", topic=topic)
                item = next(i for i in items().values() if i["question"] == issued["question"])
                self.assertNotIn(item["id"], seen)
                seen.add(item["id"])
                spec = item["check"]
                answer = spec["value"]
                if spec["kind"] == "restricted":
                    answer += " | x!=2"
                if spec["kind"] == "family":
                    answer += "+C"
                if spec["kind"] == "quantity":
                    answer = ("7.30" if "places" in spec else answer) + " " + spec["unit"]
                self.assertEqual(
                    self.call("answer", attempt=issued["attempt"], answer=answer)["status"],
                    "correct",
                )
            with self.assertRaisesRegex(ValueError, "No unused"):
                self.call("practice", topic=topic)

    def test_visible_syllabus_reference_points_to_relevant_spec_page(self):
        issued = self.call("practice", topic="differentiation")
        self.assertIn("4.3", issued["syllabus_reference"])
        self.assertTrue(issued["source"].endswith("#page=22"))

    def test_one_open_question_and_fresh_database_isolated(self):
        a = self.call("practice", topic="integration")
        with self.assertRaisesRegex(ValueError, "different topic"):
            self.call("practice", topic="algebra")
        with self.assertRaisesRegex(ValueError, "Unknown"):
            practice.handle(self.file.parent / "another.sqlite3", "solution", a["attempt"])

    def test_all_realistic_tutoring_fixtures(self):
        cases = json.loads((ROOT / "fixtures/tutoring.json").read_text())
        self.assertGreaterEqual(len(cases), 12)
        for case in cases:
            with self.subTest(prompt=case["student"]):
                reply = self.call(case["action"], **case["args"])
                for dotted, expected in case["expect"].items():
                    value = reply
                    for key in dotted.split("."):
                        value = value[int(key) if isinstance(value, list) else key]
                    self.assertEqual(value, expected)

    def test_general_lessons_and_one_hint(self):
        for topic in load("topics"):
            lesson = self.call("learn", topic=topic["id"])
            self.assertTrue(
                lesson["explanation"]
                and lesson["example"]["question"]
                and lesson["common_mistake"]
                and lesson["try"]
            )
            self.assertTrue(all(s["work"] and s["why"] for s in lesson["example"]["steps"]))
        one = self.call("unstuck", topic="differentiation", steps=["3x^2+4", "0", "0"])
        self.assertEqual(one["line"], 2)
        self.assertIn("hint", one)
        self.assertNotIn("working", one)
        alt = self.call(
            "unstuck", topic="differentiation", steps=["an alternative geometric argument"]
        )
        self.assertEqual(alt["status"], "needs-review")

    def test_known_board_and_ambiguous_routes(self):
        for unit in ["WMA11", "WMA11/01R", "WMA11/01A"]:
            self.assertEqual(self.call("route", unit=unit)["scope"], "checked-p1")
        for unit in ["WMA12", "C12", "D1", "S1", "Further Pure", "WMA11/02"]:
            self.assertNotEqual(
                self.call("route", board="Edexcel", qualification="IAL", unit=unit)["scope"],
                "checked-p1",
            )
        self.assertNotEqual(self.call("route", board="AQA", unit="WMA11")["scope"], "checked-p1")
        self.assertEqual(
            self.call("route", board="Edexcel", qualification="IAL")["scope"], "named-syllabus"
        )
        self.assertEqual(self.call("route", board="Edexcel")["scope"], "clarify")
