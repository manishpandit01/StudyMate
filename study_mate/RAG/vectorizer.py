from sentence_transformers import SentenceTransformer

_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    return _model


def create_tfidf_vectors(chunks):
    """Create embeddings (old function name kept so imports still work)."""
    if not chunks:
        raise ValueError("No document chunks provided.")

    model = get_model()
    matrix = model.encode([chunk["text"] for chunk in chunks])
    return model, matrix


def transform_question(model, question):
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    return model.encode([question])