"""Focused checks for the G33 memory and citation monitor."""
import os
import unittest
from unittest.mock import patch

from agent.cite_check import check
from agent.memory.m3_temporal import TemporalGraphMemory, normalise_date
from harness.answer import Answer
from harness.common import Corpus, approx_tokens


class TimelineMemoryTests(unittest.TestCase):
    def setUp(self):
        self.memory = TemporalGraphMemory()
        self.memory.reset("case")

    def test_date_correction_replaces_old_fact(self):
        self.memory.write("case", 1, "The matter happened on 3 March 2025.", None, {})
        self.memory.write("case", 2, "Actually it happened on 4 March 2025.", None, {})
        read = self.memory.read("case", "When did it happen?", 768, approx_tokens)
        self.assertIn("2025-03-04", read.text)
        self.assertNotIn("2025-03-03", read.text)
        self.assertEqual(normalise_date("March 4, 2025"), "2025-03-04")

    def test_earlier_section_and_amendment_note_survive_filler(self):
        self.memory.write("case", 1, "I am preparing a case note on section 17 of the Pakistan Penal Code, 1860.", None, {})
        self.memory.write("case", 2, "Please keep your answer short.", None, {})
        self.memory.write("case", 3, "I also need the exact citation for my file.", None, {})
        read = self.memory.read("case", "Has this section been amended, and when?", 768, approx_tokens)
        self.assertIn("PPC-17", read.text)
        self.assertIn("1960", read.text)
        self.assertEqual(read.doc_ids, ["PPC-17"])
        self.assertNotIn("short", read.text)
        amendment_edges = [e for e in self.memory.graphs["case"]["edges"]
                           if e["relation"] == "amended_by"]
        self.assertTrue(any("1960" in e["years_mentioned"] for e in amendment_edges))

    def test_budget_and_reset(self):
        self.memory.write("case", 1, "This matter is about dishonestly issuing a cheque on 3 March 2025.", None, {})
        read = self.memory.read("case", "Which section?", 20, approx_tokens)
        self.assertLessEqual(approx_tokens(read.text), 20)
        self.memory.reset("case")
        self.assertEqual(self.memory.read("case", "", 768, approx_tokens).text, "")

    def test_event_limit_ablation_keeps_two_latest_events(self):
        with patch.dict(os.environ, {"QA_M3_EVENT_LIMIT": "2"}):
            memory = TemporalGraphMemory()
        memory.reset("case")
        for turn, msg in enumerate(("I visited the court office.",
                                    "The clerk gave me a receipt.",
                                    "I returned the next morning."), 1):
            memory.write("case", turn, msg, None, {})
        read = memory.read("case", "What did I do?", 768, approx_tokens)
        self.assertNotIn("court office", read.text)
        self.assertIn("gave me a receipt", read.text)
        self.assertIn("next morning", read.text)


class CitationTests(unittest.TestCase):
    def test_flags_citation_not_in_retrieved_or_memory_documents(self):
        answer = Answer("See [PPC-379].", ["PPC-378"])
        result, flags = check(answer, {"PPC-378"}, Corpus())
        self.assertIs(result, answer)
        self.assertEqual(flags["ungrounded"], ["PPC-379"])
        self.assertEqual(flags["action"], "flagged")


if __name__ == "__main__":
    unittest.main()
