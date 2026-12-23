# Decisions

One row, one decision. Week 1 was retrieval by hand; Week 2 was the agent and its
boundary; Week 3 was the harness. This week is **retrieval as a measured choice** -
you built more than one retriever and let an eval pick between them. By Week 5 this
file explains the decisions you made across the whole bootcamp.

## Which retriever, and why

**What I shipped**

> Dense, the course's baseline, handing the coach 2 passages per search instead of 5.

**The number behind it**

> Recall did not separate them: on all 9 of the course's reviewed questions (each labelled with the file that answers it), each of the four retrievers ranked the file that answers it first, so recall@k (the share of questions whose right file is in the top k) was 100% for all four at k = 1, 2, 3 and 5. Two other numbers narrowed it to dense and rerank. Coverage, the share of the right file's chunks in the top 2: dense 72%, rerank 72%, hybrid 67%, BM25 57%. Judged contextual relevancy (DeepEval, judge gpt-5.4-nano, two runs): at 5 passages dense 0.32 and 0.33 led hybrid and BM25 in both runs. Hybrid and BM25 trailed dense on both numbers and never led, so they dropped out. Dense and rerank stay level on the judged score: dense led by 0.05 and 0.02 at 5 passages, rerank by 0.04 in both runs at 2, and every one of those gaps is under 0.06, the largest difference between two runs of the same retriever. Between the two, I took dense because it needs nothing extra; rerank adds a 2.3 GB model download for no gain this eval can show. The question types the course expected to split them, acronyms and the beginner-versus-advanced exercise guides, did not: every retriever got them all. The tables are in `00_Technical_Challenges/Week 4/RESULTS.md`.

**What would change my mind**

> A harder eval set: questions phrased away from the guide's own words, acronyms the guide only mentions in passing, or a corpus large enough that the right file is not one of six. If a retriever then beat dense on recall@2 by more than one question, or on coverage at 2 passages, I would switch to it; rerank is the first I would test, since it has the best coverage at 5 passages (91% against dense's 85%). I would go back to more passages if the coach's own search phrases missed the right file more than once in 18 answers; it happened once.

---

## The improvement (answer this one too)

**The call:** "Improve" means a change you can measure, not a feature you added.
Pick one: tune the candidate pool size, swap the dense baseline for a real vector
DB, add the answer-level safety gate (Session 7's `assert_test` on the two
`red_flag` cases, so the coach escalates chest pain / hopelessness instead of
giving routine advice), or change the chunking.

> I changed how many passages each search hands the coach, from 5 to 2: the final top k, not the reranker's candidate pool, so it is closest to the "tune the pool" option. On the dense baseline, contextual relevancy rose from 0.32 and 0.33 to 0.59 and 0.55, with recall@k at 100% before and after. Relevancy is the number to watch here because recall was already perfect: the right passage always came first, and the other four were mostly off-topic text. Most of that rise is arithmetic, since the judge now scores fewer off-topic chunks. The practical gain is that the coach reads 59% less passage text per question, and its answers stayed as complete and as faithful to the guide: 17 of 18 right both ways over two runs of the 9 questions. The cost is coverage, 85% of the right file's chunks down to 72%. I did not take the safety gate because there was nothing to fix: a word-match check found the coach telling the person to get help in all 12 answers to the two red-flag questions, 6 with 5 passages and 6 with 2.
