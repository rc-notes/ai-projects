"""Stage 5: turn retrieved chunks into an answer.

YOUR CODE GOES HERE. The prompt is yours to write — it is the cheapest thing
in the pipeline to change and often the most effective.
"""

from .index import Hit, client

CHAT_MODEL = "gpt-4.1-mini"

REFUSAL = "I don't have information about that in the provided text."

SYSTEM_PROMPT = f"""You answer questions using only the context the user provides.

Rules:
- Use only the context. Do not use outside knowledge.
- If the context does not contain the answer, reply exactly: "{REFUSAL}"
- After each fact, cite the chunk it came from, like [chunk 3].
- Keep the answer brief."""

USER_TEMPLATE = """Context:
{context}

Question: {question}

Answer using only the context above."""

NO_CONTEXT = "(no relevant context was found)"


def build_messages(question: str, hits: list[Hit]) -> list[dict]:
    """Assemble the messages list sent to the chat model.

    Args:
        question: the user's question.
        hits: what search() returned. May be empty.

    Returns:
        A list of {"role": ..., "content": ...} dicts — a system message
        setting the rules, and a user message carrying the context and the
        question.

    Three things your prompt has to decide, and they are real decisions:
      1. How do you label each chunk in the context so the model can refer to
         it? (hit.chunk_id exists for this.)
      2. What should it do when the context does not contain the answer? Say
         so explicitly, or it will answer from the nearest chunk regardless.
      3. What happens when `hits` is empty? Write that branch deliberately.

    Hint: Session 2's RAG_SYSTEM_TEMPLATE is a good starting point, and a
    better one once you have read Step 3's failures and edited it.
    """
    if hits:
        # Each chunk carries the same label the CLI prints under "Sources",
        # so a citation in the answer can be matched to a chunk by eye.
        context = "\n\n".join(f"[chunk {hit.chunk_id}]\n{hit.text.strip()}" for hit in hits)
    else:
        context = NO_CONTEXT

    user_prompt = USER_TEMPLATE.format(context=context, question=question)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]


def answer(question: str, hits: list[Hit]) -> str:
    """Call the chat model and return its reply as a string.

    Hint: `client().chat.completions.create(model=CHAT_MODEL, messages=...)`,
    then dig out `.choices[0].message.content`. Look up what `temperature`
    does to your results when you run the same question twice.
    """
    response = client().chat.completions.create(
        model=CHAT_MODEL,
        messages=build_messages(question, hits),
        # 0 keeps the same question giving the same answer between runs, which
        # is what makes a before/after comparison mean anything.
        temperature=0,
    )
    return (response.choices[0].message.content or "").strip()
