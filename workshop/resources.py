"""Filter a small, editorial link catalogue. Only explicit live checks use the network."""

import hashlib
import re
from urllib.error import URLError
from urllib.parse import urldefrag, urlparse
from urllib.request import Request, urlopen

from .catalog import load, normalize, topic_for
from .syllabus import BOARD, IAL, PURE1, UK

COURSES = {"ial", "uk", "aqa", "cambridge"}


def courses(board, qualification, unit):
    board, qual, unit = map(normalize, (board, qualification, unit))
    matched = COURSES.copy()
    if board:
        if board in BOARD:
            matched &= {"ial", "uk"}
        elif board in {"edexcel ial", "pearson edexcel ial"}:
            matched &= {"ial"}
        elif board in {"cambridge", "cie", "caie"}:
            matched &= {"cambridge"}
        else:
            matched &= {board} if board == "aqa" else set()
    if qual:
        if qual in IAL:
            matched &= {"ial", "cambridge"}
        elif qual in UK:
            matched &= {"uk", "aqa"} if qual not in {"9ma0", "8ma0"} else {"uk"}
        elif qual in {"a level", "as level"}:
            matched &= {"uk", "aqa", "cambridge"}
        elif qual in {"9709", "7357"}:
            matched &= {"9709": {"cambridge"}, "7357": {"aqa"}}[qual]
        else:
            return set()
    if unit:
        if re.fullmatch(r"wma11(?:/01[ar]?)?", unit):
            matched &= {"ial"}
        elif unit in PURE1:
            matched &= {"ial", "cambridge"}
        else:
            return set()
    return matched


def locator(question):
    match = re.fullmatch(
        r"(?:question|q)?(\d{1,2})(?:\(([a-z])\)|([a-z]))?(?:\(([ivx]+)\))?",
        "".join(question.lower().split()),
    )
    if not match:
        return None
    part = match[2] or match[3] or ""
    roman = match[4]
    if roman and (
        not part or roman not in {"i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"}
    ):
        return None
    return str(int(match[1])) + (f"({part})" if part else "") + (f"({roman})" if roman else "")


def accessible(record):
    url = urldefrag(record["url"]).url
    expected_hash = record.get("sha256")
    request = Request(
        url,
        method="GET" if expected_hash else "HEAD",
        headers={"User-Agent": "Maths-Workshop/1.0 resource verification"},
    )
    try:
        with urlopen(request, timeout=6) as result:
            final = urlparse(result.geturl())
            if final.hostname != urlparse(url).hostname or final.path.rstrip("/") != urlparse(
                url
            ).path.rstrip("/"):
                return False
            if expected_hash:
                body = result.read(12 * 1024 * 1024 + 1)
                return (
                    body.startswith(b"%PDF-") and hashlib.sha256(body).hexdigest() == expected_hash
                )
            return result.status == 200
    except (URLError, OSError, ValueError):
        return False


def search(
    *,
    board="",
    qualification="",
    unit="",
    topic="",
    year=None,
    session="",
    paper_code="",
    question="",
    kind="",
    live=False,
    probe=accessible,
):
    index = load("sources")
    kind = normalize(kind)
    kind = {
        "mark scheme": "scheme",
        "markscheme": "scheme",
        "ms": "scheme",
        "question paper": "paper",
        "qp": "paper",
        "revision notes": "notes",
        "worked solutions": "worked",
        "spec": "specification",
    }.get(kind, kind)
    if kind and kind not in {r["kind"] for r in index["records"]}:
        return {
            "status": "unsupported-filter",
            "results": [],
            "note": "Choose specification, index, notes, worked, paper or scheme.",
        }
    allowed = courses(board, qualification, unit)
    topic_info = topic_for(topic) if topic else None
    code = paper_code.strip().upper()
    unit_code = unit.strip().upper()
    if "/" in unit_code and code and code != unit_code:
        return {"status": "unverified", "results": [], "note": "Unit and paper code disagree."}
    if "/" in unit_code:
        code = unit_code
    if code.startswith("WMA11"):
        allowed &= {"ial"}
    series = normalize(session)
    series = {
        "summer": "june",
        "may/june": "june",
        "may june": "june",
        "jan": "january",
        "oct": "october",
    }.get(series, series)
    q = locator(question) if question else ""
    detail = bool(year or series or code or question or kind in ("paper", "scheme"))
    requested = " ".join(
        str(x)
        for x in (board, qualification, unit, topic, session, year, paper_code, question, kind)
        if x
    )
    output = {
        "results": [],
        "catalogue_checked": index["checked"],
        "lookup": requested,
        "availability": "live check requested"
        if live
        else "dated catalogue with current availability unchecked",
    }
    if question and not q:
        return {
            **output,
            "status": "unverified",
            "note": "The exact question or subpart locator could not be verified.",
        }
    if not allowed or (topic and not topic_info):
        return {
            **output,
            "status": "unverified",
            "note": "No catalogue match for all filters. Browse the named board or teach the maths without a syllabus claim.",
        }
    precise = bool(year and series and re.fullmatch(r"[A-Z0-9]+/\d{2}[A-Z]?", code))
    if question and not precise:
        return {
            **output,
            "status": "needs-details",
            "note": "Exact lookup needs the examination series, year and full paper code including any suffix. Include the question/part when seeking one.",
        }
    matches = []
    for record in index["records"]:
        if record["course"] not in allowed or (kind and record["kind"] != kind):
            continue
        if topic_info and topic_info["id"] not in record["topics"]:
            continue
        if detail:
            if "code" not in record:
                continue
            if code and not (
                record["code"] == code or ("/" not in code and record["code"].split("/")[0] == code)
            ):
                continue
            if (year and record["year"] != year) or (series and record["session"] != series):
                continue
            if q and q not in record["locators"]:
                continue
        elif "code" in record:
            continue
        # A dedicated topic page comes before a broad index. With no board, keep course labels visible.
        score = (bool(topic_info) and len(record["topics"]) == 1, record["kind"] == "specification")
        matches.append((score, record))
    matches.sort(key=lambda pair: pair[0], reverse=True)
    unavailable = 0
    for _, record in matches:
        if live and not probe(record):
            unavailable += 1
            continue
        result = {
            "title": record["title"],
            "url": record["url"],
            "reason": record["why"],
            "kind": record["kind"],
            "course": record["course"],
        }
        if detail:
            result.update(
                session=f"{record['session'].title()} {record['year']}",
                paper_code=record["code"],
                question=q or None,
                locator_status="checked in document" if q else "verified at document level",
            )
            if q:
                result["pdf_page"] = record["locators"][q]
                result["url"] += "#page=" + str(result["pdf_page"])
        output["results"].append(result)
        if len(output["results"]) == 3:
            break
    if output["results"]:
        if detail and not precise:
            output.update(
                status="candidates",
                note="These documents match the supplied filters. Confirm the series and full code before using a particular paper or scheme.",
            )
        else:
            output.update(status="matched", note="Use the reason and link for each result.")
    else:
        output.update(
            status="unavailable" if unavailable else "unverified",
            note="Could not verify a matching accessible source for these exact filters. Ask for an accessible link or the individual question.",
        )
    if unavailable:
        output["unavailable_count"] = unavailable
    return output
