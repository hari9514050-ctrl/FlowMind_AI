
def split_text(text, chunk_size=500, overlap=50):

    words = text.split()
    chunks = []

    start = 0

    while start < len(words):
        end = start + chunk_size

        chunk = " ".join(words[start:end])
        chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


if __name__ == "__main__":

    sample_text = """
    FlowMind AI is an Enterprise RAG Platform.
    Users can upload PDF documents and ask questions.
    The system retrieves relevant information.
    """

    chunks = split_text(sample_text)

    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i+1}:")
        print(chunk)

    print("\nTotal chunks:", len(chunks))
