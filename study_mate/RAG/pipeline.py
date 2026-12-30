from functools import lru_cache
from pathlib import Path

from sentence_transformers import CrossEncoder

from .chunker import chunk_documents
from .document import extract_document_text
from .generator import generate_answer
from .retriever import retrieve_relevant_chunks
from .vectorizer import create_tfidf_vectors, transform_question

@lru_cache(maxsize=1)
def _reranker():
    return CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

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

    pages = {s["page_number"]: s["text"] for s in data if s["page_number"]}
    model, matrix = create_tfidf_vectors(chunks)
    return chunks,pages, model, matrix


def answer_question(file_path, question):
    """Answer a question from one PDF or DOCX file."""
    question = (question or "").strip()
    if not question:
        raise ValueError("Question cannot be empty.")

    path = Path(file_path)
    chunks,pages, model, matrix = _build_index(str(path), path.stat().st_mtime)

    question_vector = transform_question(model, question)
    results = retrieve_relevant_chunks(
        chunks, matrix, question_vector, top_k=20, min_similarity=0.2
    )
    if results:
        scores = _reranker().predict([(question, r["text"]) for r in results])
        ranked = sorted(zip(scores, results), key=lambda x: x[0], reverse=True)
        results = [r for _, r in ranked]

    context, seen = [], set()
    for r in results:
        page = r.get("page_number")
        if page is None:
            if len(context) < 6:
                context.append(r)
        elif page not in seen and len(seen) < 3:
            seen.add(page)
            context.append({**r, "text": pages[page]})

    answer = generate_answer(question, results)

    # One source per location, best match first
    sources = []
    if "not available in the PDF" not in answer:
        for r in context:
            page = r.get("page_number")
            sources.append({
                "title": path.name if page else r["location"],
                "page": page,
                "excerpt": r["text"][:250] + "...",
            })

    return {
        "answer": answer,
        "sources": sources,
    }