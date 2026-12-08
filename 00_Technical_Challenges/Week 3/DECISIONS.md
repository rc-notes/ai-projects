# Decisions

One row, one decision. Week 1 was retrieval; Week 2 was the agent and its boundary;
this week is the **harness** - the engineering around the loop that lets it run a long,
multi-step job without drowning in its own context. By Week 5 this file explains the
decisions you made across the whole bootcamp.

## Harness, week 3

**What I changed**

> I added a piece of middleware, code that runs before every call to the coach's main model (the coordinator), that reads the facts the coach has saved about the user (up to 20) and adds them to the system prompt, the fixed instructions sent with each call, so the model no longer has to choose to call the `recall_preferences` tool to know them.

**Why**

> In a new conversation the coach had the memory and did not use it. In my memory test the coach was told that Sam is lactose intolerant and not a morning person, and 10 fresh conversations then asked a question that depends on one of those facts. Before the change 6 of the 10 replies were right: asked for a snack, it suggested Greek yogurt in 4 of 5 conversations, and in those 4 it called no tool at all. After the change 10 of 10 were right. My tests found one other failure, a weekly summary with invented details. I chose this one for two reasons: I could name its cause, which is that the lookup is optional, and it can hurt the user, who is offered a snack they cannot eat. The tables are in `00_Technical_Challenges/Week 3/RESULTS.md`. I have not completed a re-run of my seven-turn test of the whole challenge with the change, so I cannot say that nothing else changed.

**What would change my mind**

> The cost is that the saved facts are sent with every call to the main model, 53 tokens for 2 facts (a token is the unit of text a model is billed by), whether or not they matter to the question. The code adds at most 20 facts, the first 20 saved, so a newer fact would be left out. If one user had more than 20, I would add only the few closest in meaning to the user's message, so that the fact that matters is not the one left out. I would go back to the tool alone if a test showed a saved fact changing an answer it has nothing to do with, for example a workout plan altered by a food allergy. I have not run such a test.

**The recap numbers**

> The coach replaces older messages with a recap once a call passes 8,000 tokens, keeping the newest 14 messages. Both numbers are from the Session 6 notebook. In my seven-turn test it recapped 62 times over 74 calls to the coordinator, and I left the numbers alone to keep this week to one change. Raising the 8,000 is the first thing I would try next. The detail is in `00_Technical_Challenges/Week 3/RESULTS.md`.

---

## Spawn vs. route: why a deep agent? (answer this one too)

**The call:** Session 6 showed two routes to the same idea - a **deep agent** that
*spawns* subagents (the library manages their context), and a LangGraph **team** with a
**supervisor** that *routes* to specialists (you wire every edge). You built the spawn
version.

> Spawning let me define each specialist as a name, a short description and a prompt, and write no routing code: the main model read the descriptions and sent the exercise, nutrition and sleep parts of the 30-day plan to the right specialist, each working apart from the conversation and returning only its answer. The price is that the main model decides every time, and I cannot see why. It called the exercise specialist twice for one workout request, and for my weekly summary it called all three specialists and read only one of the two check-in files. In a routed team I would wire that path myself: a weekly summary would always go through a step that reads every check-in file first.
