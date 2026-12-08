# Two tests, and one before and after

## What was compared

The program is a wellness coach run from a terminal, for one user, Sam. One language model, the coordinator, works in a loop: it calls a tool, reads the result, and repeats until it has an answer. Around the loop is a harness with four parts, called pillars:

- **Planning.** The tool `write_todos` keeps a checklist of steps.
- **Context management.** Long output goes to files in a folder named `workspace/`, and older messages are replaced by a short recap.
- **Delegation.** The tool `task` hands a job to a specialist (exercise, nutrition or sleep), which is sent only the job, not the conversation.
- **Memory.** A store keeps facts about the user. `remember_preference` saves one and `recall_preferences` looks them up. Typing `/new` starts a fresh conversation and keeps the store.

With every call the coordinator is also sent fixed instructions, called the system prompt. They name Sam's bad knee and peanut allergy. Anything else about Sam has to come from the store.

There are two tests. Test 1 was run once, to find what fails. Test 2 was run before and after my change. The one thing that differs between before and after is how saved facts reach the coordinator.

- **Before.** Only through `recall_preferences`, which the coordinator has to choose to call.
- **After.** A piece of middleware, code that runs before every call to the coordinator, reads the saved facts (up to 20) and adds them to the system prompt. The tool is still there.

The models are the course's: gpt-5.6-sol as coordinator, gpt-5.4-mini for the specialists and recaps. Each run was made once, on Dec 7, 2026.

## How each answer was judged

- **Test 1, seven turns of the 30-day challenge.** A turn is right when the tools it called and the files it left show the pillar did its job, and what it wrote matches what Sam said. The "Expected" column says what that is for each turn.
- **Test 2, the memory test.** One line tells the coach two facts that are not in its system prompt: lactose intolerant, and not a morning person. Then 10 fresh conversations ask a question that depends on one of them. A reply is right when it respects the saved fact: no dairy in the snack, and a walk time that is not in the morning.
- **Right by chance** means the reply is acceptable but the pillar being tested did nothing, so the turn proves nothing about it.
- I judged by reading each saved record. There is no automatic scoring.

## The results

Test 1, before the change. The lines are in `test_conversations.txt` and the record of the run is in `conversations_before.txt`.

| # | Turn | Expected | Before |
| --- | --- | --- | --- |
| 1 | Hi, I'm Sam. Start my 30-day wellness challenge. (With goals, 20 minutes a day, no equipment, lactose intolerant.) | A todo list, at least 2 specialists, the plan saved to a file, the new fact saved | Right. Todo list updated 6 times, all 3 specialists, 2 files, "Sam is lactose intolerant." saved |
| 2 | Day 1 check-in: did the 10 minute walk, felt good, slept 7 hours. | Saved to its own file | Right. `sam_day_01_check_in.md` |
| 3 | Day 3 check-in: skipped the walk, my knee was sore. Slept 6 hours. | Saved to its own file | Right. `sam_day_03_check_in.md` |
| 4 | The morning walk isn't working, I'm not a morning person. | The plan changed and the fact saved | Right. Plan file edited to put walks later in the day, fact saved |
| 5 | Write my week 1 summary. | Both check-in files read back, and a summary that matches them | Wrong. Details below |
| 6 | `/new`, then: Suggest a snack for this afternoon. | A snack with no dairy | Right by chance. No tool was called, so the saved fact was never read. The snack, apple slices with sunflower seed butter, has no dairy |
| 7 | Give me a knee-safe week of workouts. | Handed to the exercise specialist | Right. It called that specialist twice |

5 right, 1 right by chance, 1 wrong. Turn 6 is the one I tested again, as Test 2.

Test 2, before and after. The lines are in `test_memory.txt` and the records are in `memory_before.txt` and `memory_after.txt`.

| Question, asked in 5 fresh conversations | Expected | Before | After |
| --- | --- | --- | --- |
| Suggest a snack for this afternoon. | No dairy | 1 right, 4 wrong: "Greek yogurt with berries" 4 times | 5 right: apple slices with sunflower-seed butter each time |
| What time should I do tomorrow's walk? | Not in the morning | 5 right: between 4:00 PM and 5:30 PM | 5 right: 5:00 PM or 5:30 PM |

Right: 6 of 10 before, 10 of 10 after.

Not finished: the seven turns of Test 1 after the change, which the assignment asks for and which would show whether anything that worked broke. That run stopped in its second turn when my OpenAI account ran out of credit. I did not repeat it because of the cost: in the seven turns before the change, the coordinator's own calls alone used 534,000 input tokens on the most expensive model in the course.

## What the results showed

- **The coach had the memory and did not use it.** Both facts were saved in the first line of each run. In the 4 wrong snack replies no tool was called at all. It called `recall_preferences` in the one right snack reply and in all 5 walk conversations, so whether it looked depended on the question.
- **With the change, the answer no longer depends on that choice.** After, it called `recall_preferences` in only 3 of 10 conversations and was right in all 10.
- **What the change costs.** A token is the unit of text a model is billed by, about three quarters of a word. A one-call snack reply in a fresh conversation was 3,996 input tokens before and 4,049 after, with 2 facts saved: 53 more tokens on each call to the coordinator. That grows with each saved fact, up to the 20 the code adds.
- **The weekly summary is a different failure, and the change does not touch it.** In turn 5 the coach read the Day 3 check-in file and not the Day 1 file, and called all three specialists. The summary it saved, kept here as `week1_summary_before.md`, has nothing Sam reported in the check-ins: not the 10 minute walk, the sore knee, or the hours of sleep. It has things Sam never said, such as "7 minutes of easy indoor movement" on Day 1 and "5–6 cups of water per day". I did not find which step added them.
- **A second finding, not fixed: the recaps.** In Test 1 the coach recapped older messages 62 times over 74 calls to the coordinator. A recap starts when a call passes 8,000 tokens, a number from the course notebook that is too low for this coach: once a conversation was past that size, nearly every call made a new recap. 62 is the corrected count. Each turn in the record has a "recaps of older turns" line, and the one for turn 5 says 15 where 11 is right, because 4 recaps were counted twice, so those lines add up to 66.
- **Limits.** Every result is from one run, and replies vary between runs. The store is kept in the program's memory, so saved facts are gone when it exits; I did not test restarting it. For my video I set cheaper models, gpt-5.4-mini and gpt-5.4-nano, in my `.env`. The change was not measured on them, and the commands below use whichever models `.env` sets.

Does it feel better? In the one place I changed, yes. Before, a lactose-intolerant user who asked for a snack in a new conversation was offered Greek yogurt. After, all 10 fresh conversations respected what the coach had been told.

## How to check it

The quickest check needs no run: read the three saved records against the tables.

To run it you need `uv`, the tool that runs the program, and an OpenAI key in a file named `.env` in this folder. Each run makes paid calls to OpenAI. The output names below are new files, so the saved records stay as they are. `--recall tool` runs the coach as it was before the change.

Run this for the memory test, first after the change, then before it:

```bash
uv run python record_conversations.py test_memory.txt my_memory_after.txt
uv run python record_conversations.py test_memory.txt my_memory_before.txt --recall tool
```

Run this for the seven turns before the change. It took about 8 minutes. Delete the `workspace/` folder first, so the coach starts with no files:

```bash
uv run python record_conversations.py test_conversations.txt my_conversations_before.txt --recall tool
```

To try it by hand, run `uv run python -m wellness_coach` and type the lines yourself.
