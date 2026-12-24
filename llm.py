
import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key=api_key)

def generate_answer(question, context):

    prompt = f"""
    Answer the question based only on the given context.

    Context:
    {context}

    Question:
    {question}

    If the answer is unavailable in the context,
    say "Information not found in the documents."
    """

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {"role": "user", "content": prompt}
        ],
        temperature=0.2
    )

    return response.choices[0].message.content
