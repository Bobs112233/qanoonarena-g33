# G33 memory rules (M3 timeline)

## What is stored

Each session has an in-process graph in `TemporalGraphMemory.graphs`. Its `matter` node has labelled edges to the latest user-stated event date (`occurred_on`), legal topic, other person, Act and section. Each fact records the turn that supplied it. Up to six brief user event statements are retained. For a section the user names, the graph also holds the fixed corpus's document ID and `amended_by` edges, including years mentioned in each note. These are source-backed law references, separate from user facts. The supplied corpus does not provide `valid_from` or `valid_to` for its 1,205 statute records; a note's year alone is not proof of a version's effective date.

## Write policy

The `memory_write` node runs after each answer. It extracts dates in ISO, `3 March 2025`, and `March 3, 2025` forms and normalises them to `YYYY-MM-DD`. A later explicit date or fact of the same kind replaces the older edge. The write trace records the replaced value. Generic small talk and answer-style requests are skipped. Model answers, guesses, search hits, and tool output are never saved as user facts. `reset` clears the session graph before a new conversation.

## Read policy

The `memory_read` node puts the named section, topic, date, party and Act into the prompt in that order, followed by recent user events. When the question asks about amendment history, it can add source-backed amendment notes for the named section. It excludes a corpus version whose stated validity interval does not cover the user's date. If the corpus does not provide validity dates, memory does not invent an effective date. Lines are included only while they fit the fixed 768-token budget. The section, topic, Act and date also form the retrieval hint so the fixed BM25 search can find the relevant source.

For the Step 5 memory ablation, `QA_M3_EVENT_LIMIT=2` retains two recent user events instead of the default six. `scripts/run_ablation.sh` evaluates that variant under a separate result prefix; the official four-version runs use the default. The ablation changes no fixed harness setting.

## Three short examples

1. **Earlier section:** The user names section 17 of the Pakistan Penal Code, asks for a short answer, then asks whether “this section” was amended. The read node retains `PPC-17` and the corpus amendment note; it drops the style request. The supported answer identifies the Central Laws (Statute Reform) Ordinance, 1960 and cites `PPC-17`.
2. **Correction:** The user says a matter happened on 3 March 2025, then corrects it to 4 March 2025. The write trace records `replaced: 2025-03-03`; the next read contains `2025-03-04` and no old date. A date-sensitive answer must use the corrected date.
3. **Known limit:** If the user says only “that Act” without ever naming an Act, the graph has no Act edge. The read node cannot recover it, so the bot must ask for clarification or abstain rather than guess. Likewise, an amendment year in a footnote is not treated as an effective date unless the corpus states one.
