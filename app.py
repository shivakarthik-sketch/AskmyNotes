"""
AskMyNotes - a small Flask app that lets you upload PDF notes and ask
questions about them, answered by Claude grounded in the document text.
"""

import os
import uuid

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

from utils.pdf_reader import extract_text_from_pdf, chunk_text
from utils.ai import get_answer

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
ALLOWED_EXTENSIONS = {"pdf"}
MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 MB

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# In-memory store of uploaded documents.
# NOTE: This is a simple demo store — it resets whenever the app restarts
# and isn't shared across multiple worker processes. Swap for a real
# database if you need persistence or multi-user support.
# Structure: { doc_id: { "name": str, "chunks": list[str] } }
documents: dict[str, dict] = {}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/")
def index():
    doc_list = [{"id": doc_id, "name": info["name"]} for doc_id, info in documents.items()]
    return render_template("index.html", documents=doc_list)


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file part in request."}), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Only PDF files are supported right now."}), 400

    filename = secure_filename(file.filename)
    doc_id = uuid.uuid4().hex[:8]
    saved_name = f"{doc_id}_{filename}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], saved_name)
    file.save(filepath)

    try:
        text = extract_text_from_pdf(filepath)
    except Exception as exc:
        return jsonify({"error": f"Failed to read PDF: {exc}"}), 500

    if not text.strip():
        return jsonify({"error": "No extractable text found in this PDF (it may be scanned/image-only)."}), 400

    chunks = chunk_text(text)
    documents[doc_id] = {"name": filename, "chunks": chunks}

    return jsonify({
        "id": doc_id,
        "name": filename,
        "chunk_count": len(chunks),
    })


@app.route("/ask", methods=["POST"])
def ask():
    data = request.get_json(silent=True) or {}
    doc_id = data.get("doc_id")
    question = (data.get("question") or "").strip()

    if not doc_id or doc_id not in documents:
        return jsonify({"error": "Unknown or missing document. Please upload or select a document first."}), 400

    if not question:
        return jsonify({"error": "Please enter a question."}), 400

    try:
        answer = get_answer(question, documents[doc_id]["chunks"])
    except Exception as exc:
        return jsonify({"error": f"Failed to get an answer: {exc}"}), 500

    return jsonify({"answer": answer})


@app.route("/documents", methods=["GET"])
def list_documents():
    doc_list = [{"id": doc_id, "name": info["name"]} for doc_id, info in documents.items()]
    return jsonify(doc_list)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
