# The harness and one request through it

The program is a wellness coach run from a terminal. At its centre is a loop: a language model, the coordinator, is called, asks for a tool, gets the result, and is called again until it answers. The harness is everything around that loop. It has four parts, called pillars: planning, context management, delegation and memory. Each box that belongs to a pillar starts with its name.

- A rectangle is a part of the program. A diamond is a decision. The rounded boxes are what you type and what comes back.
- The cylinders are the three OpenAI models and the two places things are kept: the memory store and the `workspace/` folder.
- A solid arrow between boxes shows what happens next. A solid arrow to a cylinder shows what is read or written there.
- A dotted arrow is a paid call to OpenAI.
- The system prompt is the fixed instructions sent with every call to the coordinator.
- A token is the unit of text a model is billed by, about three quarters of a word.
- The worker model is a cheaper model than the coordinator. A specialist is a helper with its own instructions that runs on the worker model. It is sent only the job, not the conversation.
- An embedding is a set of numbers that represents the meaning of a text, so the store can be searched by meaning.

Just to read. GitHub draws the block below as a picture:

```mermaid
flowchart TD
    U(["you type a message in the terminal"]) -->|"the message and the conversation so far"| SUM

    subgraph HARNESS["the harness"]
        SUM{"Context management<br/>is this call past 8,000 tokens?"} -->|"yes"| REC["Context management<br/>recap the messages older than the newest 14<br/>save their full text to a file"]
        SUM -->|"no"| INJ
        REC -->|"the recap and the newest messages"| INJ["Memory, my change<br/>read up to 20 saved facts from the store<br/>add them to the system prompt"]
        INJ -->|"the call, with the facts in it"| CO["the coordinator<br/>one model call"]
        CO -->|"its reply"| D{"did it ask for a tool?"}
        D -->|"write_todos"| P["Planning<br/>the todo list"]
        D -->|"task"| S["Delegation<br/>a specialist: exercise, nutrition or sleep"]
        D -->|"write_file, read_file, edit_file"| F["Context management<br/>the file tools"]
        D -->|"remember_preference, recall_preferences"| M["Memory<br/>the two memory tools"]
        D -->|"search_guide"| G["keyword search of the course's wellness guide"]
        P -->|"the tool's result"| SUM
        S -->|"only the specialist's answer"| SUM
        F -->|"the tool's result"| SUM
        M -->|"the tool's result"| SUM
        G -->|"up to 3 paragraphs"| SUM
    end

    D -->|"no, it answered"| R(["the reply, then the tools called and the files written"])

    INJ -->|"read the saved facts"| ST[("memory store<br/>kept only while the program runs")]
    M -->|"save a fact, or search by meaning"| ST
    F -->|"read and write"| WS[("workspace/ folder on disk")]
    REC -->|"the full text"| WS

    CO -. "paid call" .-> BIG[("coordinator model<br/>gpt-5.6-sol")]
    S -. "paid calls" .-> SMALL[("worker model, cheaper<br/>gpt-5.4-mini")]
    REC -. "paid call" .-> SMALL
    M -. "paid call: 1 embedding per save or search" .-> EMB[("embedding model<br/>text-embedding-3-small")]
```

1. **You type a message.** The program sends it to the harness with the conversation so far.
2. **Context check.** Before every call to the coordinator, the harness measures the call. Past 8,000 tokens, the worker model writes a recap of the messages older than the newest 14, and their full text is saved to a file.
3. **Memory, my change.** The harness reads the facts saved for the user, up to 20, and adds them to the system prompt. This makes no paid call.
4. **The coordinator is called.** It replies with an answer or with a request for a tool.
5. **Planning.** `write_todos` writes or updates the checklist of steps.
6. **Delegation.** `task` hands a job to a specialist, which runs on the worker model. Only its answer comes back.
7. **Files.** `write_file`, `read_file` and `edit_file` keep the plan, each check-in and the weekly summary in `workspace/`, so they do not have to stay in the conversation.
8. **Memory tools.** `remember_preference` saves one fact. `recall_preferences` returns up to 5 saved facts closest in meaning to a query.
9. **Guide search.** `search_guide` returns up to 3 paragraphs of the wellness guide that share words with the query.
10. **The loop repeats** from step 2 with the tool's result added, until the coordinator answers.
11. **The reply is printed,** followed by the tools called so far and the files in `workspace/`.

The coordinator model, the expensive one, is called once on each pass of the loop. The cheaper worker model does the specialists' work and the recaps. Not drawn: a general-purpose helper that `task` can also call, which runs on the coordinator model; more file tools (list, search, delete); two skill files the coach can read; the blanking of old tool results past 8,000 tokens; and `/new`, which clears the conversation and keeps the memory store. Before my change, the only way a saved fact reached the coordinator was step 8, and only when the coordinator chose to ask. The results are in `00_Technical_Challenges/Week 3/RESULTS.md`.
