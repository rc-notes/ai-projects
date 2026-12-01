# Graph and service

The program is a web service that answers questions about a wellness guide. Inside it is an agent: a language model that decides, at each step, whether to search the guide or to answer. The outer frame is the service. The inner frame is the agent's loop, which the code calls a graph.

- A rectangle is a part of the program. The diamond is a decision. The two circles mark where the loop starts and ends. The rounded boxes are the web page and an error reply.
- The cylinders are the two OpenAI models and the store on disk that holds the guide's 45 chunks, the pieces of text the guide is cut into.
- A solid arrow shows what happens next, labelled with what is passed along or which case applies.
- A dotted arrow is a paid call to OpenAI.
- A node is one step of the loop. An embedding is a set of numbers that represents the meaning of a text, so two texts about the same topic get similar numbers.
- <kbd>k</kbd> is how many chunks a search may return. It comes with the request and the model cannot change it.

Just to read. GitHub draws the block below as a picture:

```mermaid
flowchart TD
    P(["web page: frontend/index.html"]) -->|"POST /ask: the question and k, as JSON"| V

    subgraph SERVICE["the service"]
        V["check the request<br/>AskRequest"] -->|"request not valid"| X(["error 422, the agent does not run"])
        V -->|"valid request"| A1["start the agent<br/>answer_question"]
        A1 -->|"messages: the question, with k alongside"| S0

        subgraph GRAPH["the agent graph"]
            S0(("START")) -->|"the question"| AG
            AG["agent node<br/>one call to the language model<br/>system prompt with my grounding rule"] -->|"the model's reply"| R{"should_continue<br/>did the model ask for a search?"}
            R -->|"yes: the search phrase"| T["tools node<br/>search_wellness_knowledge"]
            T -->|"the returned chunks, as text"| AG
            R -->|"no"| E0(("END"))
        end

        E0 -->|"all messages so far"| A2["build the reply<br/>answer_question"]
        A2 -->|"AskResponse: answer, used_retrieval, sources, trace"| J["turn it into JSON"]
    end

    J -->|"the reply, as JSON"| P

    AG -. "paid call: messages in, reply out" .-> C[("OpenAI language model<br/>gpt-5.4-mini")]
    T -. "paid call: search phrase in, 1 embedding out" .-> E[("OpenAI embedding model<br/>text-embedding-3-small")]
    T -->|"the embedding of the search phrase"| Q[("Qdrant store on disk<br/>45 chunks and their embeddings")]
    Q -->|"the k closest chunks"| T
```

1. **The page sends the question** and <kbd>k</kbd> to the service's address `/ask`, as JSON, a text format for structured data.
2. **The service checks the request.** An empty question, or a <kbd>k</kbd> outside 1 to 10, gets error 422 and the agent does not run.
3. **The agent node calls the language model** with the question and the system prompt, its fixed instructions. The model replies with an answer or with a request to search.
4. **The decision.** If the model asked for a search, the tools node runs next. If not, the loop ends.
5. **The tools node searches.** It gets an embedding for the model's search phrase, asks the store for the <kbd>k</kbd> chunks whose embeddings are closest, and hands them back to the agent node.
6. **The loop repeats** from step 3 until the model answers.
7. **The service builds the reply** from the agent's messages: the answer, whether a search was made, the chunks returned, and the steps taken.
8. **The reply goes back to the page** as JSON.

Not drawn: the first time the service starts, it pays once to embed the 45 chunks. A question that needs no search costs 1 paid call. In my runs a wellness question cost 3: two to the language model and one to the embedding model. My change for this assignment is inside the agent node: one sentence of the system prompt was replaced by a grounding rule, that an answer to a wellness question may use only the text the search returned. The results are in `00_Technical_Challenges/Week 2/RESULTS.md`.
