
from sklearn.feature_extraction.text import TfidfVectorizer


def create_tfidf_vectors(chunks):
    """
    Convert document chunks into TF-IDF vectors.

    Args:
        chunks: List of dictionaries containing chunk text
                and source information.

    Returns:
        vectorizer: Fitted TF-IDF vectorizer.
        tfidf_matrix: Numerical representation of chunks.
    """

    if not chunks:
        raise ValueError("No document chunks provided.")

    # Extract text from each chunk
    texts = [
        chunk["text"]
        for chunk in chunks
        if chunk.get("text", "").strip()
    ]

    if not texts:
        raise ValueError("No valid text found in document chunks.")

    # Create TF-IDF vectorizer
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english"
    )

    # Convert text into numerical vectors
    tfidf_matrix = vectorizer.fit_transform(texts)

    return vectorizer, tfidf_matrix


def transform_question(vectorizer, question):
    """
    Convert a student's question into a TF-IDF vector
    using the already fitted vectorizer.
    """

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    question_vector = vectorizer.transform([question])

    return question_vector
