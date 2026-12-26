from functools import lru_cache
from pathlib import Path

from .chunker import chunk_documents
from .document import extract_document_text
from .generator import generate_answer
from .retriever import retrieve_relevant_chunks
from .vectorizer import create_tfidf_vectors, transform_question


@lru_cache(maxsize=5)
def _build_index(file_path, modified_time):
    """
    Read, chunk and embed a document.
    The result is cached; modified_time makes a changed file rebuild.
    """
    data = extract_document_text(file_path)
    chunks = chunk_documents(data, chunk_size=120, overlap=30)

    if not chunks:
        raise ValueError("No readable text found in this document.")

    model, matrix = create_tfidf_vectors(chunks)
    return chunks, model, matrix


def answer_question(file_path, question):
    """Answer a question from one PDF or DOCX file."""
    question = (question or "").strip()
    if not question:
        raise ValueError("Question cannot be empty.")

    path = Path(file_path)
    chunks, model, matrix = _build_index(str(path), path.stat().st_mtime)

    question_vector = transform_question(model, question)
    results = retrieve_relevant_chunks(
        chunks, matrix, question_vector, top_k=5, min_similarity=0.25
    )

    answer = generate_answer(question, results)

    # One source per location, best match first
    sources = {}
    if "not available in the PDF" not in answer:
        for r in results:
            page = r.get("page_number")
            sources.setdefault(r["location"], {
                "title": path.name if page else r["location"],
                "page": page,
                "excerpt": r["text"][:250] + "...",
            })

    return {
        "answer": answer,
        "sources": list(sources.values()),
    }