import requests

MODEL_NAME = "qwen3.5:2b"

SYSTEM_PROMPT = (
      "You are a study assistant. Answer the question using only "
    "the provided context.\n\n"

    "Rules:\n"

    "1. Use only passages directly relevant to the question. "
    "Ignore unrelated passages, even if they contain similar keywords.\n"

    "2. Distinguish carefully between related technical concepts, "
    "classes, interfaces, methods and terms. Do not treat them "
    "as interchangeable.\n"

    "3. Do not add facts, explanations, examples or method behaviour "
    "that the provided context does not support.\n"

    "4. Answer the exact question. Do not mix related processes, "
    "concepts or explanations unless they are necessary to answer it.\n"

    "5. Answer every part of the question without repeating points.\n"

    "6. For 'what is' questions, use 2 to 4 sentences. For explain, "
    "compare or scenario questions, use about 100 to 150 words "
    "if the context supports it.\n"

    "7. For scenario questions, state the correct choice first, "
    "then explain the reason using the context.\n"

    "8. For lifecycle, process or step-by-step questions, present "
    "the stages in their correct order according to the context.\n"

    "9. Write code only when explicitly requested. Include necessary "
    "imports and exception handling when supported by the context.\n"

    "10. If only part of the answer is available, answer the supported "
    "part and clearly state what information is missing.\n"

    "11. If none of the answer is available in the context, reply "
    "exactly: This is not available in the PDF."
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