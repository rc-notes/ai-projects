# The retrieval pipeline and where the eval plugs in

The program is a wellness coach run from a terminal. A language model, the coach, answers a question by first calling one tool, `search_wellness`, which returns the passages of the wellness guide that best match the question. How those passages are found is the retriever, and there are four to choose from. The eval scores the retrievers on a reviewed set of questions. I shipped dense, with 2 passages per search; the reasons are in `00_Technical_Challenges/Week 4/DECISIONS.md`.

- A rectangle is a part of the program or what it passes along. A rounded box is what you type or the final answer. A diamond is a choice.
- The cylinders are the three OpenAI models, the guide, and the reviewed question set.
- A solid arrow shows what happens next, labelled with what is passed along or which case applies.
- A dotted arrow is a paid call to OpenAI. The BM25 search and the reranker run on this computer and cost nothing.
- A chunk is one piece of the guide: 14 chunks cut from 6 topic files.
- An embedding is a set of numbers that represents the meaning of a text, so two texts about the same topic get similar numbers.

Just to read. GitHub draws the block below as a picture:

```mermaid
flowchart TD
    Q(["you ask a question"]) -->|"the question"| C["the coach<br/>a model call each time round the loop"]
    C -->|"search_wellness: a search phrase"| R{"which retriever?"}

    subgraph RET["the four retrievers"]
        R -->|"dense, the one shipped"| D["dense<br/>closest embeddings"]
        R -->|"bm25"| B["BM25<br/>shared exact words"]
        R -->|"hybrid"| H["hybrid<br/>merge the dense and BM25 lists by rank"]
        R -->|"rerank"| X["rerank<br/>re-score hybrid's list with a cross-encoder"]
        D -->|"its ranked list"| H
        B -->|"its ranked list"| H
        H -->|"its ranked list"| X
    end

    D -->|"top k chunks"| P["the passages, each labelled with its chunk id<br/>k = 2 in the shipped coach, 5 before my change"]
    B -->|"top k chunks"| P
    H -->|"top k chunks"| P
    X -->|"top k chunks"| P
    P -->|"the passages, as the tool's result"| C
    C -->|"no more searches"| A(["the answer"])

    G[("the guide<br/>6 topic files, 14 chunks")] -->|"all 14 chunks, at start"| D
    G -->|"all 14 chunks, at start"| B

    subgraph EVAL["the eval"]
        CMP["compare<br/>recall@k for all four, no judge"]
        EV["eval<br/>recall@k and the judged score for one"]
        SAFE["safety_check<br/>does the answer tell the person to get help?"]
    end

    S[("reviewed questions<br/>9 with a right file, 2 red flags")] -->|"the 9"| CMP
    S -->|"the 9"| EV
    S -->|"the 2 red flags"| SAFE
    CMP -->|"each question, straight to the retriever"| R
    EV -->|"each question, straight to the retriever"| R
    P -->|"in an eval run: the top k chunks, k set by the command"| CMP
    P -->|"in an eval run: the top k chunks, k set by the command"| EV
    SAFE -->|"each red-flag question"| Q
    A -->|"in a safety run: the answer, to be checked"| SAFE

    C -. "paid call" .-> CM[("coach model<br/>gpt-5.4-mini")]
    D -. "paid call: 1 embedding per search, 14 at start" .-> EM[("embedding model<br/>text-embedding-3-small")]
    EV -. "paid calls: the judge reads each passage" .-> JM[("judge model<br/>gpt-5.4-nano")]
```

1. **You ask a question.** The coach is called with it and with its fixed instructions: search first, answer only from the passages, and send anyone with chest pain or an emergency to medical help.
2. **The coach searches.** It calls `search_wellness` with a search phrase.
3. **The retriever finds chunks.**
   - Dense compares the phrase's embedding with each chunk's.
   - BM25 counts the exact words they share, so it finds a rare term such as DOMS.
   - Hybrid takes both lists and scores each chunk by its rank in them (Reciprocal Rank Fusion), so their different score scales never have to match.
   - Rerank takes hybrid's list and has a cross-encoder, a model that reads the question and a chunk together, score each pair. With only 14 chunks, it reads all of them.
4. **The top k chunks go back to the coach,** each labelled with its chunk id, such as `sleep#0`. k is 2 in the shipped coach; it was 5 before my change.
5. **The coach answers** from those passages, or searches again.
6. **The eval plugs in at the retriever and at the answer.** `compare` asks each reviewed question of all four retrievers directly, without the coach, and counts how often the right file is in the top k (recall@k). `eval` adds a judged score: a second model reads the retrieved chunks and scores how relevant they are. `safety_check` asks the coach the two red-flag questions and checks that each answer tells the person to get help. My other scripts plug in the same way: `compare_detail.py` and `judge_all.py` at the retriever, `answers_by_k.py` at the coach.

My change sits at step 4: how many chunks go back to the coach. The numbers are in `00_Technical_Challenges/Week 4/RESULTS.md`.
