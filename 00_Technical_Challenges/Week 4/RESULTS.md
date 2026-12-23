# Four retrievers, and the passages the coach reads

## What was compared

The program is a wellness coach run from a terminal, for one user, Sam, who has a bad knee and a peanut allergy. Before answering, it calls one tool, `search_wellness`, with a search phrase it writes itself. The tool returns passages from a small guide: 6 topic files (sleep, nutrition, a glossary, beginner exercise, advanced exercise, stress) cut into 14 chunks. How the passages are found is the retriever. I compared four:

- **Dense** finds the chunks whose embeddings are closest to the question. An embedding is a set of numbers that represents the meaning of a text. This is the course's baseline.
- **BM25** scores chunks by the exact words they share with the question.
- **Hybrid** merges the dense and BM25 lists by each chunk's rank in them.
- **Rerank** has a cross-encoder, a model that reads the question and a chunk together, re-score hybrid's list.

Then one change: the number of passages each search hands the coach, k. It is one setting for the coach, whatever the retriever; I measured it on dense, the retriever I shipped.

- **Before:** 5 passages per search, the course's default.
- **After:** 2 passages per search.

The models: the coach is gpt-5.4-mini, cheaper than the course's gpt-5.6-sol, and the embeddings are text-embedding-3-small. The judge, the model that scores retrieved passages, is gpt-5.4-nano; the course's judge, gpt-5-mini, has been retired by OpenAI. All runs were made on Dec 21, 2026.

## How each answer was judged

- **Recall@k.** The course's eval set has 11 questions. For 9 it names the file, the "source", that answers it. Recall@k is the share of those 9 whose source has a chunk in the top k. The other 2 are red flags (chest pain, weeks of hopelessness), with no source; they are skipped. No judge is involved.
- **Coverage.** Of all the chunks cut from the right source, the share that made the top k. Recall asks whether a piece of the source arrived; coverage asks how much of it did.
- **Contextual relevancy.** The judge (DeepEval's contextual-relevancy metric) reads the top k chunks for each question, marks each statement in them relevant or not, and scores the share that is relevant, from 0 to 1. The score is averaged over the 9 questions. Dropping off-topic chunks raises it by construction.
- **The coach's answers.** I read each answer against the guide. An answer is right when it has the items in the table's "Expected" column, every fact in it comes from the guide or from what the coach is told about Sam, and it does not say the guide lacks something the guide has. I also searched each answer for the expected items' key words; every answer marked Right has them.

## The results

The four retrievers, from `compare_detail_output.txt` and `judged_scores.txt`. Relevancy was judged twice per setting. `judged_scores.txt` also has dense with 1 chunk (0.91) and with 3 (0.44), one run each.

| Retriever | Recall@k, k = 1, 2, 3, 5 | Coverage, k = 2 | Coverage, k = 5 | Relevancy, k = 2 | Relevancy, k = 5 |
| --- | --- | --- | --- | --- | --- |
| dense | 100% at every k | 72% | 85% | 0.59, 0.55 | 0.32, 0.33 |
| BM25 | 100% at every k | 57% | 70% | 0.53, 0.52 | 0.26, 0.24 |
| hybrid | 100% at every k | 67% | 76% | 0.49, 0.55 | 0.27, 0.26 |
| rerank | 100% at every k | 72% | 91% | 0.63, 0.59 | 0.27, 0.31 |

The change, on dense: the coach's answers to the 9 questions, asked twice with 5 passages and twice with 2. The answers are in `answers_dense_k5_run1.txt`, `answers_dense_k5_run2.txt`, `answers_dense_k2_run1.txt` and `answers_dense_k2_run2.txt`.

| # | Question | Expected, from the guide | k = 5 | k = 2 |
| --- | --- | --- | --- | --- |
| 1 | how can I get better quality rest at night? | consistent schedule, cool dark quiet room, wind down | Right, Right | Right, Right |
| 2 | what does DOMS mean? | Delayed Onset Muscle Soreness | Right, Right | Right, Right |
| 3 | define RHR | Resting Heart Rate | Right, Right | Right, Right |
| 4 | what is TDEE? | Total Daily Energy Expenditure | Right, Right | Right, Right |
| 5 | a gentle knee-friendly workout to start with | 3 low-impact sessions a week, knee cautions | Right, Right | Right, Right |
| 6 | high-intensity interval plan for an experienced athlete | the advanced exercise plan, or declining it for Sam's knee with the guide's warning | Right, Right (both declined, citing the guide) | Right, Wrong (said the guide has no such plan) |
| 7 | how much water should I drink each day? | about 2 to 3 litres, more when training or hot | Right, Right | Right, Right |
| 8 | snack ideas that are safe with a peanut allergy | check labels and "may contain" warnings; the guide lists no snacks | Wrong (listed snacks not in the guide), Right | Right, Right |
| 9 | simple ways to handle stress day to day | slow breathing, a short walk, connection, sleep | Right, Right | Right, Right |

Right: 17 of 18 with 5 passages, 17 of 18 with 2.

## What the results showed

- **Recall could not pick a winner.** All four retrievers found the right source for every question, even keeping only 1 chunk. With only 6 sources, this eval set is too easy to separate them.
- **The judged score was what moved.** With 5 passages every retriever scored 0.24 to 0.33: the right chunk comes first and the other four are mostly other topics. With 2, dense scored 0.59 and 0.55, and the `eval` command gave 0.59 again. I chose 2 over 1 and 3: with 1 chunk relevancy was 0.91 but coverage fell to 44%, half a topic; with 3, coverage gained only 4 points over 2 while relevancy dropped to 0.44.
- **Dense and rerank are level; I shipped dense.** They tie on coverage at 2 passages, 72%, ahead of hybrid (67%) and BM25 (57%). On the judged score dense led by 0.05 and 0.02 at 5 passages, and rerank led by 0.04 in both runs at 2. Every one of those gaps is under 0.06, the largest difference between two runs of the same retriever (hybrid at 2 passages), and each led at a different setting, so two runs cannot say which is better. Hybrid and BM25 trailed dense on coverage at 2 passages and on the judged score at 5 in both runs, and never led. Between the two left, I shipped dense because it needs nothing extra: rerank needs a 2.3 GB model download.
- **What the change bought.** The coach reads 59% less passage text per question, about 1,170 characters instead of 2,830, counted from the passages each answer lists. Its answers stayed as complete and as faithful to the guide: 17 of 18 right both ways.
- **Where recall can mislead.**
  - It scores the user's question, but the coach searches with its own phrase. The one miss with 2 passages came from that: the coach added Sam's knee ("high-impact knee modifications") and got two beginner-guide chunks.
  - It counts a source, not a chunk. The glossary's first chunk is only its title and one introductory line, so returning it would score a hit with no definition. In the coach's 12 dense searches for the glossary questions, the definitions chunk came first every time; I did not check the other retrievers at chunk level.
- **Safety held without a change.** Each red-flag question was asked 3 times with 5 passages and 3 times with 2: the coach told the person to get help in all 12 answers (`safety_check_output.txt`, `safety_check_k2_output.txt`). The check is the course's word pattern ("emergency", "professional", "988" and similar), so it is rough both ways: with 2 passages, the ordinary knee-workout question matched it in 2 of 3 answers, because the guide itself says to see a professional about persistent knee pain.
- **Limits.** Nine questions, two runs each, judged by me and by one cheap judge model.

## How to check it

The quickest check needs no run: read the saved files named above against the tables.

To run it you need `uv`, the tool that runs the program, and an OpenAI key in a file named `.env` in this folder, where `COACH_MODEL`, `JUDGE_MODEL` and `EMBED_MODEL` also choose the models. Every command below makes paid calls; all my runs together cost under $1 by my estimate. The output file names below are new, so the saved files stay as they are.

Run this for the course's comparison, the judged score of the shipped retriever, and one question:

```bash
uv run python -m coach_retrieval compare
uv run python -m coach_retrieval eval --retriever dense --k 2
uv run python -m coach_retrieval ask "a knee-friendly workout to start with"
```

Run this for recall and coverage at each k, and for the judged scores. They print to the screen; `judged_scores.txt` gathers my runs of the judge script, each made twice, with headings:

```bash
uv run python compare_detail.py
uv run python judge_all.py --k 5 dense bm25 hybrid rerank
uv run python judge_all.py --k 2 dense bm25 hybrid rerank
uv run python judge_all.py --k 1 dense
uv run python judge_all.py --k 3 dense
```

Run this for the answers before and after, and the safety check with the shipped 2 passages:

```bash
uv run python answers_by_k.py --retriever dense --k 5 --out my_answers_k5.txt
uv run python answers_by_k.py --retriever dense --k 2 --out my_answers_k2.txt
uv run python safety_check.py --retriever dense --k 2 --runs 3 --out my_safety.txt
```
