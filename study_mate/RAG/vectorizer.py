from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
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

    return model.encode([QUERY_PREFIX+question])