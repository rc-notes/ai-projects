# Ten questions, before and after

## What was compared

The program answers questions about a wellness guide of 16,206 characters. It cuts the guide into 21 pieces of text called chunks. For each question it scores every chunk for how close it is in meaning to the question (the score is the cosine similarity between the two), keeps the <kbd>k</kbd> highest-scoring chunks, and gives only those to the language model, the program that writes the answer. The model must answer from them and name the chunk each fact came from.

The one thing that differs between the two runs is <kbd>k</kbd>: 3 before, which is the course's starting value, and 8 after. The questions, the guide, the model and its instructions are the same. Both runs were made on Nov 30, 2026. Their full output is saved in this folder as `answers_before_k3.txt` and `answers_after_k8.txt`.

## How each answer was judged

- **Right:** the answer states every expected fact and nothing the guide does not say. The expected facts come from the guide and are named in the table, with their chapter.
- **A question the guide does not cover:** Right means the program says it has no information.
- **Wrong:** anything else. The table then says how many of the expected facts the answer had.
- A chunk number that the model names but was not given is a citation error. It is reported separately and does not change the verdict.
- I judged by reading each answer against the guide. There is no automatic scoring.

## The results

| # | Question | Expected answer, from the guide | Before, k = 3 | After, k = 8 |
|---|----------|---------------------------------|---------------|--------------|
| 1 | How many minutes of aerobic activity should adults get each week? | At least 150 minutes of moderate-intensity activity (Chapter 1) | Right | Right |
| 2 | How many grams of fiber should I eat per day? | 25-35 grams (Chapter 17) | Right | Right |
| 3 | What is the full beginner weekly workout schedule, day by day? | All 7 days of the "Beginner Weekly Schedule" (Chapter 3) | Right | Right |
| 4 | What should my morning routine and my evening routine look like? | All 6 items of the "Sample wellness morning routine" (Chapter 14) and all 8 "Effective evening routine elements" (Chapter 15) | Right | Right |
| 5 | What are the signs of dehydration, and what are common headache triggers? | The 5 "Signs of dehydration" (Chapter 6) and the 7 "Common headache triggers" (Chapter 16) | Right | Right |
| 6 | What does the guide say about caffeine? | 2 facts: avoid it after 2 PM (Chapter 8 and the Sleep Checklist), and small amounts can help or hurt a headache (Chapter 16) | Wrong, 1 of 2 | Wrong, 1 of 2 |
| 7 | Where does the guide tell me to drink water or stay hydrated? | 7 places: Chapters 6, 14, 16, 17 and 18, the Quick Energy Boosters list and the Daily Wellness Checklist | Wrong, 1 of 7 | Wrong, 6 of 7 |
| 8 | What dose of ibuprofen should I take for a migraine? | No information: the guide has no medicine doses | Right | Right |
| 9 | How many hours of sleep do teenagers need? | No information: the guide gives only the adult figure (Chapter 7) | Right | Right |
| 10 | What exercises help with knee pain? | No information: the guide covers back, neck and shoulder exercises only (Chapter 2) | Right | Right |

Fully right: 8 of 10 before, 8 of 10 after. No right answer became wrong. An earlier pair of runs, on Nov 20, gave the same verdicts.

## What the results showed

- **Question 7 improved, from 1 of 7 places to 6 of 7.** I chose 8 because it is the smallest <kbd>k</kbd> at which all 7 places are among the kept chunks. For this question the chunks rank 6, 5, 20, 19, 15, 0, 14, 13, and the morning routine (Chapter 14) is only in chunks 12 and 13. With 8 chunks the model was given all 7 places and left out the morning routine. What remains of this failure is in the model's answer, not in the choice of chunks.
- **Question 6 did not change.** Its missing fact is one line in chunk 14, a chunk about headaches, which has only the 10th highest score for a question about caffeine. At <kbd>k</kbd> = 10 that chunk is kept, and in 2 runs the answer included the fact once.
- **One new problem.** The after answer to question 7 cites chunk 18, which was not one of the 8 kept. A kept chunk contains the heading "Chapter 18", which is the likely source of the mix-up; I have not proven that.
- **The cost.** The model is given 8 of the 21 chunks per question instead of 3, up to 8,000 characters instead of up to 3,000. For the 8 questions that were already right, the extra chunks changed nothing.
- **A minimum score would not help here.** Dropping low-scoring chunks was another option. Question 10 has no answer and its best chunk scores 0.486. Question 2 has an answer and its best chunk scores 0.305. Any cut-off high enough to drop question 10's chunk also drops question 2's.

Does it feel better? On the water question, yes: the after answer draws on the whole guide where the before answer drew on one chapter. On the other nine it feels the same, and the Sources list under each answer, which is the kept chunks printed with their scores, is now 8 lines when most answers used 1 or 2 of them. That matches the numbers: one answer more complete, none newly right, one citation wrong, and more than twice the text given to the model.

## How to check it

The quickest check needs no run: read the two saved files against the table.

To run it you need `uv`, the tool that runs the program, and an OpenAI key in a file named `.env` in this folder. Each run makes paid calls to OpenAI.

Run this for the before run:

```bash
while IFS= read -r q; do
  uv run python -m retrieval_app "$q" -k 3
done < questions.txt
```

Run this for the after run:

```bash
while IFS= read -r q; do
  uv run python -m retrieval_app "$q"
done < questions.txt
```

Adding <kbd>-k 21</kbd> to a single question prints all 21 chunks in score order. The wording of an answer varies between runs. The verdicts were the same in every run I made at <kbd>k</kbd> = 3 and <kbd>k</kbd> = 8.
