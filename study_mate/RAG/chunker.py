
def chunk_documents(
    extracted_data,
    chunk_size=500,
    overlap=100
):
    """
    Divide extracted document text into overlapping chunks.

    Preserve source information such as page number,
    document location and file type.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size."
        )

    chunks = []

    for section in extracted_data:

        text = section["text"].strip()

        if not text:
            continue

        words = text.split()

        start = 0

        while start < len(words):

            end = start + chunk_size

            chunk_text = " ".join(words[start:end])

            if chunk_text.strip():

                chunks.append({
                    "text": chunk_text,
                    "page_number": section.get("page_number"),
                    "location": section.get("location"),
                    "file_type": section.get("file_type")
                })

            if end >= len(words):
                break

            start = end - overlap

    return chunks
