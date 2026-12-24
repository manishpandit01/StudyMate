
from sklearn.metrics.pairwise import cosine_similarity


def retrieve_relevant_chunks(
    chunks,
    tfidf_matrix,
    question_vector,
    top_k=3,
):
    """
    Retrieve the most relevant document chunks
    using cosine similarity.
    """

    if not chunks:
        raise ValueError("No document chunks provided.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if tfidf_matrix.shape[0] != len(chunks):
        raise ValueError("Chunks and TF-IDF matrix do not match.")

    if question_vector.shape[1] != tfidf_matrix.shape[1]:
        raise ValueError("Question and document vectors do not match.")

    # Calculate cosine similarity
    similarity_scores = cosine_similarity(
        question_vector,
        tfidf_matrix
    ).flatten()

    # Sort chunks by similarity score (highest first)
    ranked_indices = similarity_scores.argsort()[::-1]

    relevant_chunks = []

    for index in ranked_indices:

        score = similarity_scores[index]

        # Ignore chunks with zero similarity
        if score <= 0:
            continue

        # Preserve original chunk information
        chunk = chunks[index].copy()

        # Add similarity score
        chunk["similarity_score"] = float(score)

        relevant_chunks.append(chunk)

        if len(relevant_chunks) == top_k:
            break

    return relevant_chunks
