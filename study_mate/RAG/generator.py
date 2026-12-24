
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM


MODEL_NAME = "google/flan-t5-small"

_tokenizer = None
_model = None
_device = None


def load_model():
    """Load FLAN-T5 once and reuse it for future questions."""
    global _tokenizer, _model, _device

    if _model is None or _tokenizer is None:
        _device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

        _model = AutoModelForSeq2SeqLM.from_pretrained(
            MODEL_NAME
        )

        _model.to(_device)
        _model.eval()

    return _tokenizer, _model, _device


def generate_answer(
    question,
    relevant_chunks,
    max_input_length=512,
    max_output_length=200
):
    """Generate an answer using retrieved document chunks."""

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not relevant_chunks:
        return (
            "I couldn't find relevant information in the "
            "uploaded material to answer this question."
        )

    tokenizer, model, device = load_model()

    context_parts = []

    for chunk in relevant_chunks:
        location = chunk.get("location")

        if not location and chunk.get("page_number"):
            location = f"Page {chunk['page_number']}"

        source = f"[{location}]" if location else ""

        context_parts.append(
            f"{source} {chunk['text']}"
        )

    context = "\n".join(context_parts)

    prompt = f"""
Answer the question using only the information in the context.

If the context does not contain the answer, clearly say that
the information is not available in the provided material.

Context:
{context}

Question:
{question}

Answer:
"""

    inputs = tokenizer(
        prompt,
        return_tensors="pt",
        max_length=max_input_length,
        truncation=True
    )

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    with torch.inference_mode():
        outputs = model.generate(
            **inputs,
            max_new_tokens=max_output_length,
            num_beams=4,
            do_sample=False,
            early_stopping=True
        )

    answer = tokenizer.decode(
        outputs[0],
        skip_special_tokens=True
    )

    return answer.strip()
