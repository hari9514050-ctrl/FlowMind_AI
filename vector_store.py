
import chromadb
import uuid
import time
import logging

from embedding import generate_embeddings


# ==========================================================
# LOGGING
# ==========================================================

logger = logging.getLogger(__name__)


# ==========================================================
# CHROMADB CONNECTION
# ==========================================================

client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection(
    name="flowmind_documents"
)


# ==========================================================
# STORE GENERAL DOCUMENTS
# ==========================================================

def store_documents(documents):
    """Store general documents in ChromaDB."""

    if not documents:
        return

    start_time = time.perf_counter()

    # Generate embeddings
    embedding_start = time.perf_counter()

    embeddings = generate_embeddings(documents)

    logger.info(
        "VECTOR STORE: Embedding generation took %.2f seconds",
        time.perf_counter() - embedding_start
    )

    # Generate IDs
    ids = [str(uuid.uuid4()) for _ in documents]

    # Store in ChromaDB
    storage_start = time.perf_counter()

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings
    )

    logger.info(
        "VECTOR STORE: ChromaDB storage took %.2f seconds",
        time.perf_counter() - storage_start
    )

    logger.info(
        "VECTOR STORE: Total time %.2f seconds",
        time.perf_counter() - start_time
    )

    print("Documents stored successfully!")


# ==========================================================
# STORE PDF CHUNKS
# ==========================================================

def store_pdf_chunks(chunks, filename):
    """Store PDF chunks in small batches with timing logs."""

    if not chunks:
        raise ValueError("No text chunks found in PDF.")

    total_start = time.perf_counter()

    logger.info(
        "VECTOR STORE: Started indexing %d chunks",
        len(chunks)
    )

    # Remove previous chunks from this same PDF
    delete_start = time.perf_counter()

    collection.delete(
        where={"source": filename}
    )

    logger.info(
        "VECTOR STORE: Delete operation took %.2f seconds",
        time.perf_counter() - delete_start
    )

    batch_size = 10

    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]

        logger.info(
            "VECTOR STORE: Processing batch starting at %d",
            start
        )

        # Generate embeddings
        embedding_start = time.perf_counter()

        embeddings = generate_embeddings(batch)

        logger.info(
            "VECTOR STORE: Embedding generation for %d chunks took %.2f seconds",
            len(batch),
            time.perf_counter() - embedding_start
        )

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
        storage_start = time.perf_counter()

        collection.upsert(
            ids=ids,
            documents=batch,
            embeddings=embeddings,
            metadatas=metadatas
        )

        logger.info(
            "VECTOR STORE: ChromaDB upsert for %d chunks took %.2f seconds",
            len(batch),
            time.perf_counter() - storage_start
        )

        print(
            f"Processed {start + len(batch)} / {len(chunks)} chunks"
        )

    logger.info(
        "VECTOR STORE: Total indexing time %.2f seconds",
        time.perf_counter() - total_start
    )

    print(f"Successfully indexed {filename}")
    print(f"Total chunks stored: {len(chunks)}")


# ==========================================================
# SEARCH DOCUMENTS
# ==========================================================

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


# ==========================================================
# TEST SEMANTIC SEARCH
# ==========================================================

if __name__ == "__main__":

    results = search_documents("What is FlowMind AI?")

    print("\nSemantic Search Results:")

    if results["documents"] and results["documents"][0]:

        for document in results["documents"][0]:
            print("\nDocument:", document)

    else:
        print("No documents found.")
