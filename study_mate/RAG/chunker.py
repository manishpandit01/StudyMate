from itertools import groupby

def chunk_documents(extracted_data, chunk_size=120, overlap=30):
    if chunk_size <= 0 or not 0 <= overlap < chunk_size:
        raise ValueError("Need chunk_size > 0 and 0 <= overlap < chunk_size.")

    chunks = []
    key = lambda s: (s.get("file_type"), s.get("page_number"))

    for (file_type, page_number), sections in groupby(extracted_data, key):
        words = [(w, s.get("location")) for s in sections for w in s["text"].split()]

        for start in range(0, len(words), chunk_size - overlap):
            piece = words[start:start + chunk_size]
            first, last = piece[0][1], piece[-1][1]
            chunks.append({
                "text": " ".join(w for w, _ in piece),
                "page_number": page_number,
                "location": first if first == last else f"{first} to {last}",
                "file_type": file_type,
            })
            if start + chunk_size >= len(words):
                break

    return chunks