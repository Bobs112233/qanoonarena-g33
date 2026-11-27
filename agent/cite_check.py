"""Runtime citation monitor (Step 4, item 2).

The agent calls check() in the cite_check node, after generation and before memory_write.
`allowed_ids` holds every document id the bot saw this turn (retrieved + memory).

Baseline behaviour: pass the answer through unchanged and only report flags.
Your task: decide what to do with ungrounded citations (flag only, drop them, or block
the answer and abstain), implement it here, and state your choice in your report.
The flags you return are written to the cite_check span of every trace.
"""
from __future__ import annotations

import re


def check(answer, allowed_ids: set[str], corpus) -> tuple[object, dict]:
    # A model may put a bracketed id in the prose but omit it from the JSON list.
    inline = re.findall(r"\[([A-Za-z0-9][A-Za-z0-9\-_.@#/]*)\]", answer.answer)
    cited = list(dict.fromkeys([*answer.citations, *inline]))
    allowed_base = {a.split("@")[0] for a in allowed_ids}
    ungrounded = [
        c for c in cited
        if c not in allowed_ids and c.split("@")[0] not in allowed_base
    ]
    flags = {
        "ungrounded": ungrounded,
        "n_ungrounded": len(ungrounded),
        "unknown_ids": [c for c in cited if not corpus.exists(c)],
        "action": "flagged" if ungrounded else "none",
    }
    return answer, flags
