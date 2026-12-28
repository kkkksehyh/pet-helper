import os
import psycopg
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)
client = OpenAI()

def retrieval(question, top_k=3):
    result = client.embeddings.create(model="text-embedding-3-small", input=question)
    with psycopg.connect(os.environ["DB_URL"]) as conn:
        rows = conn.execute(
            "SELECT content FROM pet_docs ORDER BY embedding <=> %s::vector LIMIT %s",
            (str(result.data[0].embedding), top_k)).fetchall()
    return [row[0] for row in rows]

if __name__ == "__main__":
    for doc in retrieval(input("질문: ")):
        print(doc)
        print("-----")