"""
pdf_reader.py

Handles extracting raw text from uploaded PDF files and splitting that
text into manageable, overlapping chunks for retrieval.
"""

from pypdf import PdfReader


def extract_text_from_pdf(filepath: str) -> str:
    """
    Extract all text from a PDF file.

    Args:
        filepath: Path to the PDF file on disk.

    Returns:
        The full extracted text as a single string. Pages are joined
        with double newlines so downstream chunking can still respect
        page boundaries loosely.
    """
    reader = PdfReader(filepath)
    pages_text = []

    for page in reader.pages:
        text = page.extract_text() or ""
        pages_text.append(text.strip())

    return "\n\n".join(pages_text)


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """
    Split text into overlapping chunks by character count.

    Overlap helps avoid losing context that straddles a chunk boundary
    (e.g. a sentence cut in half).

    Args:
        text: The full text to split.
        chunk_size: Max characters per chunk.
        overlap: Number of characters shared between consecutive chunks.

    Returns:
        A list of text chunks.
    """
    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == text_length:
            break

        start = end - overlap

    return chunks
