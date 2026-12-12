"""An exact checker for a small published answer language. All arithmetic is local."""

from __future__ import annotations

import re
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

NUM = r"(?:\d{1,10}(?:\.\d{1,10})?|\.\d{1,10})"
TOKEN = re.compile(rf"{NUM}|[x()+*/^-]")
MAX_DEGREE = 12


class Unsupported(ValueError):
    """The answer is outside the language that can be checked."""


def scalar(text):
    parts = text.strip().split("/")
    if len(parts) > 2 or any(not re.fullmatch(rf"[+-]?{NUM}", s.strip()) for s in parts):
        raise Unsupported("Use an integer, a terminating decimal or a fraction.")
    numbers = [Fraction(p.strip()) for p in parts]
    if len(numbers) == 2 and not numbers[1]:
        raise Unsupported("A denominator of zero has no defined value.")
    return numbers[0] if len(numbers) == 1 else numbers[0] / numbers[1]


def tidy(poly):
    result = {k: v for k, v in poly.items() if v}
    if any(
        k > MAX_DEGREE or max(v.numerator.bit_length(), v.denominator.bit_length()) > 400
        for k, v in result.items()
    ):
        raise Unsupported("This polynomial exceeds the checker's degree or coefficient limit.")
    return result


def add(left, right, sign=1):
    terms = left.copy()
    for k, coefficient in right.items():
        terms[k] = terms.get(k, 0) + sign * coefficient
    return tidy(terms)


def multiply(left, right):
    terms = {}
    for i, a in left.items():
        for j, b in right.items():
            terms[i + j] = terms.get(i + j, 0) + a * b
    return tidy(terms)


class Polynomial:
    """Recursive-descent grammar for rational polynomials in x, with bounded input."""

    def __init__(self, text):
        # Scan in place. Removing whitespace first would turn '1 2' into '12'.
        self.tokens = []
        pos = 0
        while pos < len(text):
            if text[pos].isspace():
                pos += 1
                continue
            match = TOKEN.match(text, pos)
            if not match:
                raise Unsupported("Use x, numbers, parentheses and polynomial operations.")
            self.tokens.append(match[0])
            pos = match.end()
        if not self.tokens or len(self.tokens) > 72:
            raise Unsupported("Use a nonempty polynomial of at most 72 tokens.")
        self.pos = 0

    @property
    def next(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else ""

    def take(self):
        value = self.next
        self.pos += 1
        return value

    def expression(self):
        value = self.term()
        while self.next in ("+", "-"):
            sign = 1 if self.take() == "+" else -1
            value = add(value, self.term(), sign)
        return value

    def term(self):
        value = self.signed()
        while self.next in ("*", "/", "x", "("):
            op = self.take() if self.next in ("*", "/") else "*"
            factor = self.signed()
            if op == "/":
                if self.next in ("x", "("):
                    raise Unsupported(
                        "Group a quotient before implicit multiplication, or write an explicit product."
                    )
                if set(factor) != {0}:
                    raise Unsupported(
                        "Division by zero or an expression in x needs a domain check."
                    )
                factor = {0: 1 / factor[0]}
            value = multiply(value, factor)
        return value

    def signed(self):
        if self.next in ("+", "-"):
            sign = self.take()
            value = self.signed()
            return {k: -v for k, v in value.items()} if sign == "-" else value
        value = self.atom()
        if self.next == "^":
            self.take()
            exponent = self.take()
            if not re.fullmatch(r"[0-8]", exponent):
                raise Unsupported("Use an integer power between zero and eight.")
            if not value and exponent == "0":
                raise Unsupported("The expression 0^0 needs a convention.")
            power = {0: Fraction(1)}
            for _ in range(int(exponent)):
                power = multiply(power, value)
            return power
        return value

    def atom(self):
        token = self.take()
        if token == "(":
            value = self.expression()
            if self.take() != ")":
                raise Unsupported("Check the closing parenthesis.")
            return value
        if token == "x":
            return {1: Fraction(1)}
        return tidy({0: scalar(token)})


def polynomial(text):
    parser = Polynomial(text)
    result = parser.expression()
    if parser.next:
        raise Unsupported("Unexpected notation. Use an explicit multiplication sign when needed.")
    return result


def pair(text):
    entries = text.split(",")
    if len(entries) != 2:
        raise Unsupported("Write the two coordinates separated by a comma.")
    return tuple(scalar(v) for v in entries)


def interval(text):
    if text[:1] not in ("(", "[") or text[-1:] not in (")", "]"):
        raise Unsupported("Write a bounded interval with a bracket or parenthesis at each end.")
    left, right = pair(text[1:-1])
    if left >= right:
        raise Unsupported("This format needs two distinct endpoints in increasing order.")
    return left, right, text[0], text[-1]


def roots(text):
    if text.startswith("{") and text.endswith("}"):
        text = text[1:-1]
    return frozenset(scalar(x) for x in text.split(","))


def restricted(text):
    parts = re.split(r"\s*\|\s*|\s+(?:for|where)\s+(?=x\s*(?:≠|!=))", text, flags=re.IGNORECASE)
    if len(parts) == 1:
        return polynomial(parts[0]), frozenset()
    if len(parts) != 2:
        raise Unsupported("Write an expression followed by | and its excluded x values.")
    excluded = []
    for clause in parts[1].split(","):
        match = re.fullmatch(r"x\s*(?:!=|≠)\s*(.+)", clause.strip())
        if not match:
            raise Unsupported("Write each excluded value as x!=a.")
        excluded.append(scalar(match[1]))
    return polynomial(parts[0]), frozenset(excluded)


def family(text):
    # Recognise a free additive C only. A fixed offset is absorbed into it.
    pattern = r"(?:\+\s*C\s*$|^\s*C\s*\+)"
    matches = list(re.finditer(pattern, text))
    if len(matches) != 1:
        return polynomial(text), False
    p = polynomial(re.sub(pattern, "", text, count=1))
    p.pop(0, None)
    return p, True


def quantity(text, spec):
    match = re.fullmatch(r"(.+?)\s*([A-Za-z]+(?:\^?2|²)?)?", text)
    if not match:
        raise Unsupported("Write one number followed by the requested unit.")
    value, unit = match[1].strip(), (match[2] or "").replace("²", "^2")
    if unit.endswith("2") and "^" not in unit:
        unit = unit[:-1] + "^2"
    numeric = scalar(value)
    if unit != spec["unit"]:
        return False, "The answer must include the requested unit and dimension."
    if "places" in spec:
        places = spec["places"]
        if not re.fullmatch(rf"[+-]?\d+\.\d{{{places}}}", value):
            return False, f"Show the requested {places} decimal places, including trailing zeroes."
        target = Decimal(spec["value"]).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
        return numeric == Fraction(
            target
        ), "Check rounding only after computing the unrounded result."
    return numeric == scalar(spec["value"]), "Check the magnitude in the stated unit."


def check(spec, answer):
    """Return a verdict with a reason. Unsupported notation has its own outcome."""
    method = spec["kind"]
    guide = spec["verify"]
    if not isinstance(answer, str) or not answer.strip() or len(answer) > 240:
        return {
            "verdict": "unverified",
            "reason": "Supply a written answer of 1–240 characters.",
            "verify": guide,
        }
    text = answer.strip().replace("−", "-").replace("×", "*").replace("²", "^2")
    try:
        if method == "quantity":
            equal, reason = quantity(text, spec)
        elif method == "restricted":
            expr, domain = restricted(text)
            equal = expr == polynomial(spec["value"]) and domain == frozenset(
                map(scalar, spec["exclude"])
            )
            reason = "Check both the simplified expression and all excluded inputs."
        elif method == "family":
            poly, free = family(text)
            target = polynomial(spec["value"])
            target.pop(0, None)
            equal = free and poly == target
            reason = "Check the powers and include a free additive constant C."
        elif method == "pair":

            def point(s):
                return pair(s[1:-1] if s.startswith("(") and s.endswith(")") else s)

            equal = point(text) == point(spec["value"])
            reason = "Check both coordinates in the specified order."
        else:
            parse = {
                "number": scalar,
                "polynomial": polynomial,
                "interval": interval,
                "roots": roots,
            }[method]
            equal = parse(text) == parse(spec["value"])
            reason = {
                "interval": "Check both endpoints and whether each is included.",
                "roots": "Check that every root satisfies the original equation and none is missing.",
                "polynomial": "The coefficients do not agree after exact expansion.",
                "number": "The exact numerical values differ.",
            }[method]
    except Unsupported as error:
        return {"verdict": "unverified", "reason": str(error), "verify": guide}
    return {
        "verdict": "correct" if equal else "incorrect",
        "reason": "The supported answer conditions agree." if equal else reason,
        "verify": guide,
    }
