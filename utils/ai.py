"""
ai.py

Handles finding the most relevant chunks of a document for a given
question (simple keyword-overlap retrieval, no external embedding
service required) and calling the Anthropic API to generate an answer
grounded in those chunks.
"""

import os
import re
from anthropic import Anthropic

# The client picks up ANTHROPIC_API_KEY from the environment automatically.
_client = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic()
    return _client


_WORD_RE = re.compile(r"[a-zA-Z0-9']+")


def _tokenize(text: str) -> set[str]:
    return {w.lower() for w in _WORD_RE.findall(text)}


def find_relevant_chunks(question: str, chunks: list[str], top_k: int = 4) -> list[str]:
    """
    Rank chunks by simple keyword overlap with the question and return
    the top_k most relevant ones, in their original document order.

    This is intentionally lightweight (no embeddings/vector DB) so the
    app has zero extra infrastructure to run. Swap this out for a real
    embedding-based retriever later if you need better accuracy on
    large documents.
    """
    if not chunks:
        return []

    question_words = _tokenize(question)
    if not question_words:
        return chunks[:top_k]

    scored = []
    for idx, chunk in enumerate(chunks):
        chunk_words = _tokenize(chunk)
        overlap = len(question_words & chunk_words)
        scored.append((overlap, idx, chunk))

    # Sort by relevance, but keep only chunks with at least one shared word
    # unless nothing matches at all (then just fall back to the first chunks).
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [s for s in scored[:top_k] if s[0] > 0]

    if not top:
        top = scored[:top_k]

    # Restore original document order for readability in the prompt.
    top.sort(key=lambda x: x[1])
    return [chunk for _, _, chunk in top]


def get_answer(question: str, chunks: list[str], model: str = "claude-sonnet-4-6") -> str:
    """
    Answer a question using only the provided document chunks as context.

    Args:
        question: The user's question.
        chunks: Full list of chunks for the document (relevant ones are
            selected internally via find_relevant_chunks).
        model: Which Claude model to use.

    Returns:
        The model's answer as plain text.
    """
    relevant_chunks = find_relevant_chunks(question, chunks)

    if not relevant_chunks:
        return "I couldn't find any content in this document to answer that question."

    context = "\n\n---\n\n".join(relevant_chunks)

    system_prompt = (
        "You are a helpful assistant that answers questions using ONLY the "
        "provided notes/document excerpts as your source of truth. "
        "If the excerpts don't contain enough information to answer the "
        "question, say so clearly instead of guessing or using outside "
        "knowledge. Keep answers concise and directly reference the "
        "relevant part of the notes when helpful."
    )

    user_message = (
        f"Document excerpts:\n\n{context}\n\n"
        f"Question: {question}"
    )

    client = _get_client()

    response = client.messages.create(
        model=model,
        max_tokens=1000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )

    text_parts = [block.text for block in response.content if block.type == "text"]
    return "\n".join(text_parts).strip() or "I wasn't able to generate an answer."
