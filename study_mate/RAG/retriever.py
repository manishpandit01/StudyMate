from sklearn.metrics.pairwise import cosine_similarity
import re
def expand_query(question):
    """
    Expand a question with relevant keywords
    to improve TF-IDF retrieval.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    question = re.sub(
        r"\bip\s*v\s*([46])\b", r"IPv\1",
        question.strip(), flags=re.IGNORECASE
    )

    keyword_map = {
        "ip address": "internet address unique number host node IPv4 IPv6",
        "ipv4": "IP address internet protocol 4 bytes",
        "ipv6": "IP address internet protocol 16 bytes",
        "dns": "domain name system hostname IP address resolution",
    }

    expanded_terms = []

    question_lower = question.lower()

    for keyword, related_terms in keyword_map.items():
        if keyword in question_lower:
            expanded_terms.append(related_terms)

    return question + " " + " ".join(expanded_terms)

def retrieve_relevant_chunks(
    chunks,
    tfidf_matrix,
    question_vector,
    top_k=3,
    min_similarity=0.05
):
    """
    Retrieve the most relevant document chunks
    using cosine similarity.
    """

    if not chunks:
        raise ValueError("No document chunks provided.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if not 0 <= min_similarity <=1:
        raise ValueError("min_similarity must be between 0 and 1.")
    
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
        if score <= min_similarity:
            continue

        # Preserve original chunk information
        chunk = chunks[index].copy()

        # Add similarity score
        chunk["similarity_score"] = float(score)

        relevant_chunks.append(chunk)

        if len(relevant_chunks) == top_k:
            break

    return relevant_chunks
