# Decisions

One row one decision. This week is the first one. By Week 5 this file will explain what decisions you made during this bootcamp.

## Retrieval, week 1

**What I changed**

> I raised <kbd>k</kbd> from 3 to 8, where <kbd>k</kbd> is how many chunks of the wellness guide my program hands to the language model: it cuts the guide into 21 chunks and keeps the <kbd>k</kbd> closest in meaning to the question.

**Why**

> Two of my ten test answers were incomplete, mostly because chunks holding the missing facts were not among the 3 kept. I chose 8 because it is the smallest <kbd>k</kbd> that keeps all 7 places where the guide talks about drinking water. The answer to that question went from naming 1 of the 7 places to 6. The count of fully right answers stayed at 8 of 10, and nothing that was right broke. The other incomplete answer, on caffeine, did not change, because the chunk with its missing fact ranks only 10th in closeness to the question. The cost is that the model is given 8 of the 21 chunks per question instead of 3, and one answer now cites a chunk it was not given. The table is in `00_Technical_Challenges/Week 1/RESULTS.md`.

**What would change my mind**

> I would go back to 3 if cost per question mattered more than complete answers to broad questions, since the 8 answers that were already right did not need the extra chunks. I would also go back if the wrong citation spread from one answer to several. Raising <kbd>k</kbd> further is not my next step: at 10 the caffeine chunk is kept, and the answer still used it in only 1 of 2 runs. I would try smaller chunks for that, and a change to the model's instructions for the one water place, the morning routine, that the model was given and left out.
