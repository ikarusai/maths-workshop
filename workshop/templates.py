"""Small original question families. Integers are chosen in the pack manifest."""

from fractions import Fraction
from functools import lru_cache

from .catalog import load


def variant(topic, a, b):
    if topic == "algebra":
        question = (
            f"A parabola has y = (x − {a})² − {b * b}. Give all its x-intercepts as x values."
        )
        kind, value = "roots", f"{a - b},{a + b}"
        working = [
            f"At an intercept the height is zero, so (x − {a})² = {b * b}.",
            f"Both signs of the square root are possible. Adding {a} gives {a - b} and {a + b}.",
        ]
        verify, ref = "Test both zeros in the displayed curve.", "1.3, 1.5"
    elif topic == "graphs":
        question = f"A line joins (0, {b}) to ({a}, {b + 2 * a}). Give its height at x = {a + 1}."
        kind, value = "number", str(b + 2 * (a + 1))
        working = [
            f"The rise is {2 * a} for a run of {a}, giving slope 2.",
            f"Starting at height {b}, move {a + 1} units horizontally to reach height {value}.",
        ]
        verify, ref = "Use both points to determine a single straight line.", "2.1"
    elif topic == "trigonometry":
        question = f"A sector has radius {a} cm and angle {b}/5 radians. Give the arc length in cm."
        kind, value = "quantity", str(Fraction(a * b, 5))
        working = [
            "Radian measure expresses an arc length as a multiple of the radius.",
            f"The arc length is {a} × {b}/5 = {value} cm.",
        ]
        verify, ref = "Multiply the radius by the angle in radians.", "3.2"
    elif topic == "differentiation":
        question = f"For y = {a}x³ + x, find the gradient when x = {b}."
        kind, value = "number", str(3 * a * b * b + 1)
        working = [
            f"The power rule gives y′ = {3 * a}x² + 1.",
            f"Evaluate the gradient function at {b} to obtain {value}.",
        ]
        verify, ref = "Differentiate before substituting the input.", "4.2, 4.3"
    elif topic == "integration":
        question = (
            f"A curve has derivative {2 * a}x and height {b} at x = 0. Find its height at x = 2."
        )
        kind, value = "number", str(4 * a + b)
        working = [
            f"Integration gives y = {a}x² + C. At zero the squared term vanishes, so C = {b}.",
            f"Substitute x = 2 to obtain {value}.",
        ]
        verify, ref = "Use the initial height to fix the integration constant.", "5.1, 5.2"
    else:
        raise ValueError("Undefined topic family.")
    answer = {"kind": kind, "value": value, "verify": verify}
    if kind == "quantity":
        answer["unit"] = "cm"
    return {
        "id": f"{topic}-{a}-{b}",
        "topic": topic,
        "template": f"{topic}-family",
        "question": question,
        "specification": ref,
        "check": answer,
        "working": working,
    }


@lru_cache(maxsize=1)
def items():
    pack = load("p1")
    generated = [
        variant(topic, a, b) for topic, pairs in pack["variants"].items() for a, b in pairs
    ]
    return {item["id"]: item for item in [*pack["items"], *generated]}
