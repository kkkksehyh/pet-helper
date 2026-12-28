import os
import psycopg
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)
client = OpenAI()

# 거리가 이 값보다 크면 관련 없는 자료로 봅니다 (작을수록 비슷함). 테스트하며 조절하세요.
MAX_DISTANCE = 0.65


def _parse(text):
    """덩어리 글을 {title, url, content}로 바꿉니다."""
    lines = text.splitlines()
    title = lines[0].strip().strip("[]")
    url = ""
    body = []
    for line in lines[1:]:
        if line.startswith("링크:"):
            url = line.removeprefix("링크:").strip()
        elif not line.startswith("질문 예시:"):
            body.append(line)
    return {"title": title, "url": url, "content": "\n".join(body).strip()}


def _query(question, top_k):
    result = client.embeddings.create(model="text-embedding-3-small", input=question)
    vector = str(result.data[0].embedding)
    with psycopg.connect(os.environ["DB_URL"]) as conn:
        return conn.execute(
            "SELECT content, embedding <=> %s::vector AS distance "
            "FROM pet_docs ORDER BY distance LIMIT %s",
            (vector, top_k)).fetchall()


def search_care_docs(question, top_k=3):
    """관련 자료 목록을 돌려줍니다. 맞는 자료가 없으면 []."""
    if not question.strip():
        return []
    return [_parse(content) for content, distance in _query(question, top_k)
            if distance <= MAX_DISTANCE]


if __name__ == "__main__":
    q = input("질문: ")
    for content, distance in _query(q, 3):
        mark = "사용" if distance <= MAX_DISTANCE else "제외"
        print(f"{distance:.3f} [{mark}] {_parse(content)['title']}")
    print(search_care_docs(q))