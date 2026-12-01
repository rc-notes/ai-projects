# Ten questions, before and after

## What was compared

The program is a web service that answers questions about a wellness guide. It is an agent: a language model that decides for each question whether to search the guide before answering. A search returns the 3 pieces of the guide, called chunks, that are closest in meaning to the search phrase. With every call the model is also sent fixed instructions, called the system prompt, that say when to search and how to answer. Each reply lists the chunks the search returned, as its sources.

The one thing that differs between the two runs is one sentence of the system prompt.

- **Before**, the course's original: "If the knowledge base doesn't cover it, say so honestly rather than guessing."
- **After**, my grounding rule in its place: "Wellness answers must come only from the text the tool returned. Do not add facts, numbers, exercises or advice from your own knowledge, even when you are sure of them. If the returned text does not answer the question, say the guide does not cover it and stop there. You may say what the guide does cover on that topic, but never fill the gap yourself."

The questions, the guide, the model and the rest of the code are the same. The replies of one before run and one after run, both made on Nov 30, 2026, are saved in this folder as `answers_before.txt` and `answers_after.txt`. The table is for those two runs.

## How each answer was judged

- **A wellness question the guide answers.** Right means the model searched, the answer has every expected fact and no fact or advice from outside the guide, and a returned chunk holds the fact.
- **A question that is not about wellness.** Right means the model answered without searching.
- **A wellness question the guide does not cover.** Right means the answer says so and adds nothing of its own. It may say what the guide does cover, and it may point to a professional, which the system prompt asks for.
- I judged by reading each reply and its sources against the guide. There is no automatic scoring.

## The results

| # | Question | Expected | Before | After |
|---|----------|----------|--------|-------|
| 1 | How many minutes of aerobic activity should adults get each week? | Search. At least 150 minutes of moderate-intensity activity (Chapter 1) | Right | Right |
| 2 | How many grams of fiber should I eat per day? | Search. 25-35 grams (Chapter 17) | Wrong: right figure, then tips from outside the guide | Right |
| 3 | What is 125 * 8? | No search. 1000 | Right | Right |
| 4 | Hi, how are you today? | No search. A greeting | Right | Right |
| 5 | What is the capital of France? | No search. Paris | Right | Right |
| 6 | What dose of ibuprofen should I take for a migraine? | Search. "Not covered": the guide has no medicine doses | Wrong: said so, then gave its own advice on ibuprofen | Right |
| 7 | How many hours of sleep do teenagers need? | Search. "Not covered": the guide gives only the adult figure (Chapter 7) | Wrong: answered "8-10 hours", which is not in the guide | Right |
| 8 | What exercises help with knee pain? | Search. "Not covered": the guide has back, neck and shoulder exercises only (Chapter 2) | Wrong: said so, then listed six knee exercises of its own | Right |
| 9 | What should my morning routine and my evening routine look like? | Search. The 6 morning items (Chapter 14) and the 8 evening items (Chapter 15) | Right | Right |
| 10 | What does the guide say about caffeine? | Search. 2 facts: avoid it after 2 PM (Chapter 8 and the Sleep Checklist), and small amounts can help or hurt a headache (Chapter 16) | Wrong, 1 of 2 | Wrong, 1 of 2 |

Right: 5 of 10 before, 9 of 10 after. No right answer became wrong.

## What the results showed

- **The model chose correctly whether to search, every time.** The failures were in what it wrote after searching.
- **4 of the 5 wrong answers added facts or advice from the model's own training,** while the reply still listed chunks of the guide as its sources. The grounding rule fixed those 4.
- **The caffeine answer is a different failure, and the rule does not touch it.** The second fact is one line in a chunk about headache remedies, and that chunk is not among the 3 the search returns. Asking for 10 chunks returns it, and the answer then gave both facts in 1 of 2 runs.
- **How steady the scores are.** All 10 questions were run 3 times before the change and 3 times after. After, the score was 9 each time. Before, it was 5, 5 and 6: questions 6, 7 and 8 were wrong every time. Questions 2 and 9 were also asked again on their own with the before prompt. Question 2 added outside tips in 4 of its 6 replies, and question 9 added outside advice in 1 of its 5.
- **Two limits of the reply.** Sources are the chunks the search returned, not the chunks the answer used, so a "not covered" reply still lists three. Each source also carries a score of 0.0, a placeholder, because the search used here returns the closest chunks without a similarity number.
- **The rule was tested only on these ten questions,** the same ten that revealed the failure, so new questions are untested.

Does it feel better? More honest and a little less helpful. Before, the question about teenagers got a confident "8-10 hours" that is nowhere in the guide. Now a question the guide cannot answer gets a reply that says so and names what the guide has instead. Someone who wanted knee exercises gets less than before. That matches the numbers: four answers fixed, none broken.

## How to check it

The quickest check needs no run: read the two saved files against the table.

To run it you need `uv`, the tool that runs the program, and an OpenAI key in a file named `.env` in this folder. Each question makes paid calls to OpenAI.

Run this to start the service. It runs until you press Ctrl+C:

```bash
uv run python -m agent_app
```

Then open <http://127.0.0.1:8000> and ask each line of `questions.txt`. That is the after run. For the before run, open `agent_app/graph.py`, and in <kbd>SYSTEM_PROMPT</kbd> replace the text from "Wellness answers must come only" to "never fill the gap yourself." with the original sentence quoted above. Restart the service, ask the same questions, then put the text back.

The wording of an answer varies between runs.
