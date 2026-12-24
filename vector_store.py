
import chromadb
import uuid
from embedding import generate_embeddings

# Persistent ChromaDB database
client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection(
    name="flowmind_documents"
)


def store_documents(documents):
    """Store general documents in ChromaDB."""

    if not documents:
        return

    embeddings = generate_embeddings(documents)
    ids = [str(uuid.uuid4()) for _ in documents]

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings
    )

    print("Documents stored successfully!")


def store_pdf_chunks(chunks, filename):
    """Store PDF chunks in small batches."""

    if not chunks:
        raise ValueError("No text chunks found in PDF.")

    # Remove previous chunks from this same PDF
    collection.delete(
        where={"source": filename}
    )

    batch_size = 10

    # Process chunks batch by batch
    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]

        # Generate embeddings for current batch
        embeddings = generate_embeddings(batch)

        # Generate unique IDs
        ids = [
            str(uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{filename}_{start + i}"
            ))
            for i in range(len(batch))
        ]

        # Create metadata
        metadatas = [
            {
                "source": filename,
                "chunk_index": start + i
            }
            for i in range(len(batch))
        ]

        # Store batch in ChromaDB
        collection.upsert(
            ids=ids,
            documents=batch,
            embeddings=embeddings,
            metadatas=metadatas
        )

        print(f"Processed {start + len(batch)} / {len(chunks)} chunks")

    print(f"Successfully indexed {filename}")
    print(f"Total chunks stored: {len(chunks)}")


def search_documents(query, top_k=3):

    total_documents = collection.count()

    if total_documents == 0:
        return {"documents": [[]], "metadatas": [[]]}

    query_embedding = generate_embeddings([query])

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(top_k, total_documents)
    )

    return results


if __name__ == "__main__":

    results = search_documents("What is FlowMind AI?")

    print("\nSemantic Search Results:")

    if results["documents"] and results["documents"][0]:
        for document in results["documents"][0]:
            print("\nDocument:", document)
    else:
        print("No documents found.")
