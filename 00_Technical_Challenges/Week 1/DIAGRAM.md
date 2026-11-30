# Pipeline

The program answers a question about a wellness guide in 5 steps.

- A rectangle is a step: its number and name, then the function that does it. Step 4 also shows the value of <kbd>k</kbd>, the number of chunks it keeps.
- The slanted box is the guide's file. The rounded boxes are the question and what is printed. The cylinders are the two OpenAI models.
- A solid arrow is data moving inside the program, labelled with what it is.
- A dotted arrow is a paid call to OpenAI.

Just to read. GitHub draws the block below as a picture:

```mermaid
flowchart TD
    G[/"the guide: data/HealthWellnessGuide.txt"/] -->|"the file to read"| S1["Step 1: load<br/>load_corpus"]
    S1 -->|"the guide's text: 1 string, 16,206 characters"| S2["Step 2: split<br/>split_corpus"]
    S2 -->|"21 chunks: list of strings"| S3["Step 3: embed<br/>build_index"]
    S3 -->|"matrix: 21 rows x 1,536 numbers"| S4["Step 4: search<br/>search, k = 8"]
    S2 -->|"21 chunks: list of strings"| S4
    Q(["the question: 1 string"]) -->|"the question"| S4
    S4 -->|"8 Hits: chunk number, text, score"| S5["Step 5: answer<br/>answer"]
    Q -->|"the question"| S5
    S5 -->|"the answer: 1 string, then the 8 Hits"| O(["printed on screen"])

    S3 -. "paid call: 21 chunks in, 21 embeddings out" .-> E[("OpenAI embedding model<br/>text-embedding-3-small")]
    S4 -. "paid call: the question in, 1 embedding out" .-> E
    S5 -. "paid call: messages in, answer out" .-> C[("OpenAI language model<br/>gpt-4.1-mini")]
```

1. **Load.** Reads the guide into one string.
2. **Split.** Cuts it into 21 chunks: pieces of 1,000 characters, each sharing 200 characters with the one before, the last one shorter.
3. **Embed.** Gets an embedding for each chunk from OpenAI. An embedding is a set of numbers that represents the meaning of a text, here 1,536 numbers. The 21 of them stacked are the matrix.
4. **Search.** Gets an embedding for the question, scores each chunk against it by cosine similarity, a number that is higher the closer two embeddings are, and keeps the <kbd>k</kbd> = 8 highest. A kept chunk is a Hit: its number, text and score. This step needs the chunks' text as well as the matrix, hence the second arrow from step 2.
5. **Answer.** Sends the model its instructions, the 8 kept chunks and the question as messages, and prints the reply followed by the 8 Hits.

Every run makes all three paid calls, because the embeddings are not saved between runs. My change for this assignment is in step 4: <kbd>k</kbd> went from 3 to 8. The results are in `00_Technical_Challenges/Week 1/RESULTS.md`.
