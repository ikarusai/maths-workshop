import unittest
from fractions import Fraction

from workshop.catalog import load
from workshop.checker import check, polynomial
from workshop.templates import items


class CheckerTests(unittest.TestCase):
    def verdict(self, key, value):
        return check(items()[key]["check"], value)["verdict"]

    def test_every_handwritten_question_has_independently_solved_answer(self):
        answers = {
            "gate-window": "[-1.50,10/2]",
            "crossing-heights": "{4,-1.5}",
            "one-contact": "54/2",
            "missing-input": "x+x+x+7 | x ≠ 2",
            "slide-vertex": "(3,-3)",
            "line-crossing": "-(5/2)(x-4)-1",
            "brass-arc": "7.30 m",
            "fan-angle": "1.75 rad",
            "tile-edge": "66 cm²",
            "tangent-at-minus-one": "10-(x+1)",
            "normal-on-axis": "-(x-4)/3",
            "two-gradients": "6,2",
            "restore-a-curve": "x*(x*(4x-2)+3)+15",
            "all-primitives": "C + x*(3x^2+4x-6)+13",
            "two-conditions": "x*(2x^2-5)-5",
        }
        self.assertEqual(set(answers), {i["id"] for i in load("p1")["items"]})
        for key, answer in answers.items():
            with self.subTest(key=key):
                self.assertEqual(self.verdict(key, answer), "correct")

    def test_every_parameterised_item(self):
        for topic, pairs in load("p1")["variants"].items():
            for a, b in pairs:
                answer = {
                    "algebra": f"{a + b},{a - b}",
                    "graphs": str((b + 2 * a) + 2),
                    "trigonometry": f"{Fraction(b, 5) * a} cm",
                    "differentiation": str((a * b * b) * 3 + 1),
                    "integration": str(b + Fraction(2 * a, 2) * 2**2),
                }[topic]
                with self.subTest(topic=topic, a=a, b=b):
                    self.assertEqual(self.verdict(f"{topic}-{a}-{b}", answer), "correct")
        self.assertEqual(len(items()), 25)

    def test_incorrect_endpoints_and_extraneous_roots(self):
        for answer in ["(-3/2,5]", "[-3/2,5)", "(-3/2,5)"]:
            self.assertEqual(self.verdict("gate-window", answer), "incorrect")
        for answer in ["4", "-1.5,4,0", "-1.5,4,3"]:
            self.assertEqual(self.verdict("crossing-heights", answer), "incorrect")

    def test_domain_restrictions_survive_cancellation(self):
        for answer in ["3x+7", "3x+7 | x!=0", "3x+7 | x!=2,x!=5"]:
            self.assertEqual(self.verdict("missing-input", answer), "incorrect")
        self.assertEqual(self.verdict("missing-input", "3*x+7 | x!=4/2"), "correct")
        self.assertEqual(self.verdict("missing-input", "3x+7+0/(x-3) | x!=2"), "unverified")

    def test_natural_domain_condition(self):
        answer = "3x + 7 for x ≠ 2"
        self.assertEqual(self.verdict("missing-input", answer), "correct")
        self.assertEqual(self.verdict("missing-input", "3x+7 where x != 4"), "incorrect")

    def test_rounding_units_and_dimensions(self):
        for answer in ["7.3 m", "7.296 m", "7.30", "7.30 cm", "7.29 m", "7.30 m²"]:
            self.assertEqual(self.verdict("brass-arc", answer), "incorrect")
        self.assertEqual(self.verdict("tile-edge", "66 cm"), "incorrect")
        self.assertEqual(self.verdict("tile-edge", "66 cm^2"), "correct")

    def test_arbitrary_constant_is_required_and_offsets_are_equivalent(self):
        self.assertEqual(self.verdict("all-primitives", "3x^3+4x^2-6x"), "incorrect")
        self.assertEqual(self.verdict("all-primitives", "3x^3+4x^2-6x+5+C"), "correct")
        self.assertEqual(self.verdict("restore-a-curve", "4x^3-2x^2+3x+C"), "unverified")

    def test_expression_precedence_and_expansions(self):
        self.assertEqual(polynomial("-x^2"), {2: -1})
        self.assertEqual(polynomial("(-x)^2"), {2: 1})
        self.assertEqual(polynomial("(x+1)(x-1)"), {2: 1, 0: -1})
        self.assertEqual(polynomial("3(x-2)/2"), {1: Fraction(3, 2), 0: -3})

    def test_unsupported_grammar_has_actionable_verification(self):
        for raw in [
            "",
            "x^100",
            "1/2x",
            "1/0",
            "x/x",
            "sqrt(x)",
            "x.__class__",
            "3 4",
            "1.2.3",
            "0^0",
            "x+1=5",
            "a" * 241,
            "(" * 40 + "x" + ")" * 40,
        ]:
            result = check(items()["tangent-at-minus-one"]["check"], raw)
            self.assertEqual(result["verdict"], "unverified", raw)
            self.assertTrue(result["reason"] and result["verify"])
