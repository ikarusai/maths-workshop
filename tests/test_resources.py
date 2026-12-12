import unittest
from unittest.mock import patch

from workshop.catalog import load
from workshop.resources import accessible, search


class ResourceTests(unittest.TestCase):
    exact = {"paper_code": "WMA11/01R", "year": 2024, "session": "May/June", "question": "Q7(a)"}

    def test_paper_and_scheme_have_independent_verified_pages(self):
        results = search(**self.exact)["results"]
        self.assertEqual(
            [(r["kind"], r["pdf_page"]) for r in results], [("paper", 16), ("scheme", 17)]
        )
        self.assertTrue(
            all(r["question"] == "7(a)" and r["paper_code"] == "WMA11/01R" for r in results)
        )

    def test_wrong_session_variant_subpart_board_or_topic_is_withheld(self):
        for change in [
            {"year": 2023},
            {"session": "January"},
            {"paper_code": "WMA11/01A"},
            {"question": "7(b)"},
            {"board": "Cambridge"},
            {"qualification": "UK A Level"},
            {"topic": "trigonometry"},
            {"unit": "WMA11/01"},
        ]:
            self.assertEqual(search(**{**self.exact, **change})["results"], [], change)

    def test_standard_and_regional_subparts_are_checked_independently(self):
        standard = {**self.exact, "paper_code": "WMA11/01", "question": "Q7(a)(ii)"}
        found = search(**standard)["results"]
        self.assertEqual([r["pdf_page"] for r in found], [18, 17])
        self.assertTrue(
            all(r["question"] == "7(a)(ii)" and r["paper_code"] == "WMA11/01" for r in found)
        )
        self.assertEqual(search(**{**standard, "paper_code": "WMA11/01R"})["results"], [])

    def test_partial_lookup_uses_candidates_without_assuming_session(self):
        results = search(year=2024, kind="scheme")
        self.assertEqual(results["status"], "candidates")
        self.assertEqual(results["results"][0]["session"], "June 2024")
        self.assertEqual(search(year=2024, question="7(a)")["status"], "needs-details")

    def test_resource_kind_aliases_and_unknown_filters(self):
        reply = search(**self.exact, kind="mark scheme")
        self.assertEqual([r["kind"] for r in reply["results"]], ["scheme"])
        self.assertEqual(search(kind="something else")["status"], "unsupported-filter")

    def test_shortlist_is_relevant_and_bounded(self):
        for options in [
            {},
            {"board": "Edexcel", "qualification": "IAL", "topic": "calculus"},
            {"board": "Cambridge", "qualification": "9709"},
            {"board": "AQA", "qualification": "UK A Level"},
        ]:
            r = search(**options)
            self.assertTrue(0 < len(r["results"]) <= 3)
            self.assertTrue(
                all(x["reason"] and x["url"].startswith("https://") for x in r["results"])
            )

    def test_unavailable_sources_do_not_turn_into_exact_matches(self):
        no = search(**self.exact, live=True, probe=lambda record: False)
        self.assertEqual(no["status"], "unavailable")
        self.assertEqual(no["results"], [])
        one = search(**self.exact, live=True, probe=lambda r: r["kind"] == "paper")
        self.assertEqual(len(one["results"]), 1)
        self.assertEqual(one["unavailable_count"], 1)
        with patch("workshop.resources.urlopen", side_effect=TimeoutError):
            self.assertFalse(accessible(load("sources")["records"][0]))

    def test_changed_pdf_is_not_verified_by_http_status(self):
        from io import BytesIO

        record = next(r for r in load("sources")["records"] if r["kind"] == "paper")
        reply = BytesIO(b"%PDF-changed")
        reply.geturl = lambda: record["url"]
        with patch("workshop.resources.urlopen", return_value=reply):
            self.assertFalse(accessible(record))
