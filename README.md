# AskMyNotes

Upload PDF notes, then ask questions about them — answered by Claude, grounded only in your document's text.

## Setup

```bash
cd AskMyNotes
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Set your Anthropic API key as an environment variable:

```bash
export ANTHROPIC_API_KEY="your-key-here"   # Windows: set ANTHROPIC_API_KEY=your-key-here
```

## Run

```bash
python app.py
```

Then open **http://localhost:5000** in your browser.

## How it works

1. **Upload** — you upload a PDF, which is saved to `uploads/` and its text extracted via `utils/pdf_reader.py`, then split into overlapping chunks.
2. **Ask** — when you ask a question, `utils/ai.py` picks the most relevant chunks (simple keyword-overlap scoring — no vector DB needed) and sends them to Claude along with your question.
3. **Answer** — Claude is instructed to answer using only those excerpts, and says so if the document doesn't contain the answer.

## Notes & next steps

- Storage is in-memory (`documents` dict in `app.py`) — restarting the server clears uploaded documents. Swap in SQLite/Postgres for persistence.
- Retrieval is keyword-based for simplicity. For large or dense documents, consider swapping `find_relevant_chunks` in `utils/ai.py` for real embeddings (e.g. `voyage-3` or OpenAI embeddings) + a vector store.
- Only `.pdf` is supported today; extending `pdf_reader.py`/`app.py` to handle `.txt` or `.docx` would be straightforward.
- No auth — anyone with access to the app can see all uploaded documents. Add login/session scoping before deploying publicly.
