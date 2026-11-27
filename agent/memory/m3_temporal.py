"""M3 timeline memory for user facts, dates, and source-backed law references.

Each conversation has a small graph represented by fact nodes and labelled edges.
Only user messages create facts. The fixed corpus provides version metadata for a
section the user named; retrieved hits and model answers never become user facts.
"""
from __future__ import annotations

import os
import re
from datetime import date

from harness.common import Corpus

from .base import Memory, MemoryRead

MONTHS = {name.lower(): n for n, name in enumerate(
    ("January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"), 1)}
MONTH = "|".join(MONTHS)
DATE_PATTERNS = (
    re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b"),
    re.compile(rf"\b(\d{{1,2}})\s+({MONTH})\s+(\d{{4}})\b", re.I),
    re.compile(rf"\b({MONTH})\s+(\d{{1,2}}),?\s+(\d{{4}})\b", re.I),
)
ACTS = {"Pakistan Penal Code": "PPC", "Code of Civil Procedure": "CPC",
        "Contract Act": "CA", "Limitation Act": "LA", "Specific Relief Act": "SRA",
        "Transfer of Property Act": "TPA", "Arms Act": "AA"}
SECTION = re.compile(r"\bsection\s+([0-9]+[A-Za-z]?)\b", re.I)
DOC_ID = re.compile(r"\b(?:PPC|CPC|CA|LA|SRA|TPA|AA)-[0-9]+[A-Za-z]?\b", re.I)
TOPIC = re.compile(r"\b(?:matter|case|question)\s+about\s+(.+?)(?:[.!?]|$)", re.I)
PARTY = re.compile(r"\b(?:(?:other person involved is|person involved was)\s+(?:my\s+)?|it was my\s+)(.+?)(?:[.!?]|$)", re.I)
CORRECTION = re.compile(r"\b(?:actually|correction|instead|i meant|not my|rather)\b", re.I)
LOW_VALUE = re.compile(r"\b(?:keep your answer short|exact citation|talked to my family|messages from that time|people from the area saw|tried to settle)\b", re.I)


def normalise_date(text: str) -> str | None:
    for i, pattern in enumerate(DATE_PATTERNS):
        found = pattern.search(text)
        if found:
            a, b, c = found.groups()
            try:
                if i == 0:
                    return date(int(a), int(b), int(c)).isoformat()
                if i == 1:
                    return date(int(c), MONTHS[b.lower()], int(a)).isoformat()
                return date(int(c), MONTHS[a.lower()], int(b)).isoformat()
            except ValueError:
                return None
    return None


class TemporalGraphMemory(Memory):
    code = "M3"
    backend = None
    seed = 13

    def __init__(self):
        self.graphs: dict[str, dict] = {}
        self.corpus = Corpus()
        # The default keeps six events. The environment switch supports the
        # required within-memory ablation without changing fixed harness settings.
        self.event_limit = max(1, min(6, int(os.getenv("QA_M3_EVENT_LIMIT", "6"))))

    def reset(self, session_id):
        self.graphs[session_id] = {"facts": {}, "events": [], "law_versions": {}, "edges": []}

    def _graph(self, session_id):
        if session_id not in self.graphs:
            self.reset(session_id)
        return self.graphs[session_id]

    def _sections(self, msg: str, graph: dict) -> list[str]:
        ids = [m.group().upper() for m in DOC_ID.finditer(msg)]
        act = next((code for name, code in ACTS.items() if name.lower() in msg.lower()), None)
        if not act:
            act = graph["facts"].get("act", {}).get("value")
        if act:
            ids.extend(f"{act}-{m.group(1).upper()}" for m in SECTION.finditer(msg))
        return list(dict.fromkeys(ids))

    def read(self, session_id, query, budget_tokens, count_tokens) -> MemoryRead:
        graph = self._graph(session_id)
        facts = graph["facts"]
        lines = []
        for kind, label in (("section", "Named section"), ("topic", "Matter"),
                            ("occurred_on", "Occurred on"), ("party", "Other person"),
                            ("act", "Act")):
            if kind in facts:
                fact = facts[kind]
                lines.append((f"{label}: {fact['value']}", fact, None))
        section = facts.get("section", {}).get("value")
        as_of = facts.get("occurred_on", {}).get("value")
        for version in graph["law_versions"].get(section, []):
            vf, vt = version["valid_from"], version["valid_to"]
            if as_of and ((vf and vf > as_of) or (vt and as_of >= vt)):
                continue
            if vf or vt:
                lines.append((f"Corpus version {version['doc_id']}: {vf or 'unknown'} to {vt or 'present'}",
                              version, version["doc_id"]))
            if re.search(r"amend|change|history|when", query, re.I):
                for note in version["amended_by"][-2:]:
                    lines.append((f"Corpus amendment note [{version['doc_id']}]: {note}",
                                  version, version["doc_id"]))

        for event in reversed(graph["events"]):
            lines.append((f"User fact (turn {event['turn']}): {event['text']}", event, None))

        kept, ids, items, used = [], [], [], 0
        for line, item, doc_id in lines:
            cost = count_tokens(line) + 1
            if used + cost <= budget_tokens:
                kept.append(line)
                items.append(item)
                if doc_id:
                    ids.append(doc_id)
                used += cost
        hint = " ".join(str(facts[k]["value"]) for k in
                        ("section", "topic", "act", "occurred_on") if k in facts)
        return MemoryRead(text="\n".join(kept), doc_ids=list(dict.fromkeys(ids)),
                          items=items, retrieval_hint=hint[:500])

    def write(self, session_id, turn, user_msg, answer, state):
        graph = self._graph(session_id)
        facts = graph["facts"]
        written = []

        def put(kind: str, value: str):
            value = value.strip()
            if not value or facts.get(kind, {}).get("value") == value:
                return
            old = facts.get(kind)
            facts[kind] = {"kind": kind, "value": value, "turn": turn}
            graph["edges"] = [e for e in graph["edges"] if e["relation"] != kind]
            graph["edges"].append({"from": "matter", "relation": kind, "to": value, "turn": turn})
            written.append({"kind": kind, "value": value, "turn": turn,
                            "replaced": old["value"] if old else None})

        when = normalise_date(user_msg)
        if when:
            put("occurred_on", when)
        for name, code in ACTS.items():
            if name.lower() in user_msg.lower():
                put("act", code)
                break
        topic = TOPIC.search(user_msg)
        if topic:
            put("topic", topic.group(1))
        party = PARTY.search(user_msg)
        if party and "?" not in party.group(1):
            put("party", party.group(1))

        sections = self._sections(user_msg, graph)
        if sections:
            put("section", sections[-1])
            for section in sections:
                versions = [d for d in self.corpus.docs.values() if d.base_id == section]
                if versions:
                    graph["law_versions"][section] = [
                        {"doc_id": d.doc_id, "valid_from": d.meta.get("valid_from"),
                         "valid_to": d.meta.get("valid_to"), "amended_by": d.meta.get("amended_by") or []}
                        for d in versions]
                    graph["edges"] = [e for e in graph["edges"]
                                      if not (e["from"] == section and e["relation"] == "amended_by")]
                    for version in graph["law_versions"][section]:
                        for note in version["amended_by"]:
                            graph["edges"].append({
                                "from": section, "relation": "amended_by", "to": note,
                                "years_mentioned": re.findall(r"\b(?:18|19|20)\d{2}\b", note),
                                "source": version["doc_id"],
                            })
                    written.append({"kind": "law_reference", "value": section, "turn": turn})

        # Generic filler and answer-style requests are not durable legal facts.
        if not sections and not topic and not LOW_VALUE.search(user_msg) and "?" not in user_msg:
            event = user_msg.strip()[:300]
            if CORRECTION.search(event) and graph["events"]:
                graph["events"][-1] = {"turn": turn, "text": event}
            else:
                graph["events"].append({"turn": turn, "text": event})
                graph["events"] = graph["events"][-self.event_limit:]
            written.append({"kind": "event", "turn": turn, "text": event})
        return written
