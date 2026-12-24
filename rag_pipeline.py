
from vector_store import search_documents
from llm import generate_answer


def retrieve_context(question):

    results = search_documents(question, top_k=3)

    documents = results.get("documents", [])

    if not documents or not documents[0]:
        return None

    context = "\n\n".join(documents[0])

    return context


def ask_flowmind(question):

    print("\nSearching documents...")

    context = retrieve_context(question)

    if not context:
        return "Information not found in the uploaded documents."

    print("Generating AI answer...")

    answer = generate_answer(question, context)

    return answer


if __name__ == "__main__":

    print("\n===== FLOWMIND AI =====")
    print("Enterprise RAG Platform")

    while True:

        question = input("\nAsk FlowMind AI (type exit to stop): ")

        if question.lower() == "exit":
            print("Thank you for using FlowMind AI!")
            break

        answer = ask_flowmind(question)

        print("\nFlowMind AI Answer:")
        print(answer)
