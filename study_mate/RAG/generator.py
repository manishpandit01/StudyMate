import requests

MODEL_NAME = "qwen3.5:2b"

SYSTEM_PROMPT = (
    "Answer only the question, using only the context. "
    "For a simple question, answer in 2 or 3 sentences. "
    "If the question asks to explain, describe, compare or show code, "
    "or has several parts, write at least 100 words, "
    "with a short paragraph for each part. "
    "Do not add facts that are not in the context. "
    "If the answer is not there, say: "
    "This is not available in the PDF."
)

def generate_answer(question, relevant_chunks):
    if not relevant_chunks:
        return "This is not available in the PDF."

    context = "\n\n".join(chunk["text"] for chunk in relevant_chunks)

    response = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT} ,
                {"role": "user", "content": 
                   f"Context:\n{context}\n\nQuestion: {question}"},
            ],
            "stream": False,
            "think": False,
            "options": {"temperature": 0, "num_ctx": 4096},
        },
        timeout=300,
    )
    if not response.ok:
        print("Ollama error:", response.text)
    response.raise_for_status()
    return response.json()["message"]["content"].strip()