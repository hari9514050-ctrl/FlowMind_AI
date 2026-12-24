
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

# Initialize ChromaDB embedding function
embedding_function = DefaultEmbeddingFunction()

def generate_embeddings(texts):
    embeddings = embedding_function(texts)
    return embeddings


if __name__ == "__main__":
    sample_texts = [
        "FlowMind AI is an Enterprise RAG Platform.",
        "Users can upload PDF files and ask questions."
    ]

    vectors = generate_embeddings(sample_texts)

    print("Embedding successful!")
    print("Total embeddings:", len(vectors))
    print("Vector dimensions:", len(vectors[0]))
