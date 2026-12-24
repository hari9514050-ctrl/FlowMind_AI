
import chromadb
import uuid
import logging
import time

from embedding import generate_embeddings

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize ChromaDB
client = chromadb.PersistentClient(path="./chroma_db")

collection = client.get_or_create_collection(
    name="flowmind_documents"
)


def store_documents(documents):

    if not documents:
        return

    embeddings = generate_embeddings(documents)

    ids = [str(uuid.uuid4()) for _ in documents]

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings
    )

    logger.info("Documents stored successfully!")


def store_pdf_chunks(chunks, filename):

    if not chunks:
        raise ValueError("No text chunks found in PDF.")

    start_time = time.time()

    logger.info(
        "VECTOR STORE: Started indexing %s chunks",
        len(chunks)
    )

    batch_size = 10

    for start in range(0, len(chunks), batch_size):

        batch = chunks[start:start + batch_size]

        logger.info(
            "VECTOR STORE: Starting embedding generation"
        )

        embedding_start = time.time()

        embeddings = generate_embeddings(batch)

        logger.info(
            "VECTOR STORE: Embedding completed in %.2f seconds",
            time.time() - embedding_start
        )

        ids = [
            str(uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{filename}_{start + i}"
            ))
            for i in range(len(batch))
        ]

        metadatas = [
            {
                "source": filename,
                "chunk_index": start + i
            }
            for i in range(len(batch))
        ]

        logger.info("VECTOR STORE: Starting ChromaDB upsert")

        upsert_start = time.time()

        collection.upsert(
            ids=ids,
            documents=batch,
            embeddings=embeddings,
            metadatas=metadatas
        )

        logger.info(
            "VECTOR STORE: Upsert completed in %.2f seconds",
            time.time() - upsert_start
        )

        logger.info(
            "Processed %s / %s chunks",
            start + len(batch),
            len(chunks)
        )

    logger.info(
        "VECTOR STORE: Successfully indexed %s",
        filename
    )

    logger.info(
        "VECTOR STORE: Total indexing time %.2f seconds",
        time.time() - start_time
    )


def search_documents(query, top_k=3):

    total_documents = collection.count()

    if total_documents == 0:
        return {
            "documents": [[]],
            "metadatas": [[]]
        }

    query_embedding = generate_embeddings([query])

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(top_k, total_documents)
    )

    return results
