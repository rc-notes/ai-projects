# Decisions

One row, one decision. Week 1 was retrieval; this week is the agent and its boundary. By
Week 5 this file explains the decisions you made across the whole bootcamp.

## Agentic search, week 2

**What I changed**

> I replaced one sentence of the system prompt, the fixed instructions my service sends to its language model on every call, with a grounding rule: an answer to a wellness question may use only the text that the search of the wellness guide returned, and when that text has no answer the model must say the guide does not cover it and add nothing of its own.

**Why**

> On my ten test questions, 5 answers were wrong, and 4 of them failed the same way: the model searched the guide, then added facts or advice from its own training, such as "8-10 hours" of sleep for teenagers and six knee exercises, while the reply still listed pieces of the guide as its sources. With the rule, right answers went from 5 of 10 to 9 of 10, and nothing that was right broke. Over three runs each, the after score was 9 every time and the before score was 5, 5 and 6. The one answer still wrong, on caffeine, is a search problem that this change does not touch: the piece of the guide with its second fact is not among the 3 the search returns. The table is in `00_Technical_Challenges/Week 2/RESULTS.md`.

**What would change my mind**

> A system prompt is an instruction the model usually follows, not a guarantee. If answers from outside the guide showed up again on new questions, I would add a checking step: a second call that is given the answer and the returned text and replaces the answer with "the guide does not cover this" when the text does not support it. I would loosen the rule if users wanted general advice beyond the guide, and have the reply mark which part came from the guide.

---

## Structured I/O: dataclass vs. Pydantic (answer this one too)

**The call:** the API contract in `schemas.py` is Pydantic, not a `@dataclass` like Week 1's `Hit`.

> Pydantic checks values as well as holding them, and converts them to and from JSON: a request asking for 999 pieces of the guide, where the limit is 10, was rejected with error 422 before any call to the model. A dataclass is enough for values that stay inside the program.
