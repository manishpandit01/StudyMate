from study_mate.rag.document import extract_document_text
from study_mate.rag.chunker import chunk_documents
from study_mate.rag.vectorizer import create_tfidf_vectors, transform_question
from study_mate.rag.retriever import expand_query, retrieve_relevant_chunks
from study_mate.rag.generator import generate_answer


data = extract_document_text(r"media\study_materials\unit-2_Book.pdf")
chunks = chunk_documents(data)
vectorizer, matrix = create_tfidf_vectors(chunks)

import inspect
print("Embeddings:", "SentenceTransformer" in inspect.getsource(create_tfidf_vectors))
print("Chunks:", len(chunks))


import re

previous = ""

while True:
    question = input("\nQuestion (or 'exit'): ").strip()
    if question.lower() == "exit":
        break
    if not question:
        continue

    full_question = question
    if previous and re.search(r"\b(that|it|this|those|them)\b", question, re.I):
        full_question = f"{previous}. {question}"
    else:
        previous = question

    q_vector = transform_question(vectorizer, expand_query(full_question))
    results = retrieve_relevant_chunks(
        chunks, matrix, q_vector, top_k=5, min_similarity=0.25
    )
    print("Pages:", [r["location"] for r in results])
    print("ANSWER:", generate_answer(full_question, results))