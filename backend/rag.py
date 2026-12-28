"""돌봄 자료 검색. pgvector에 저장한 자료(pet_docs)에서 질문과 비슷한 글을 찾는다.

search_care_docs(질문) -> [{"title": 제목, "url": 주소, "content": 본문}, ...]
맞는 글이 없으면 []를 돌려준다.
"""
import os

import psycopg
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)

# 거리가 이 값보다 크면 관련 없는 자료로 본다 (작을수록 비슷함)
MAX_DISTANCE = 0.65


def _parse(text):
    lines = text.splitlines()
    url, body = "", []
    for line in lines[1:]:
        if line.startswith("링크:"):
            url = line.removeprefix("링크:").strip()
        elif not line.startswith("질문 예시:"):
            body.append(line)
    return {"title": lines[0].strip().strip("[]"), "url": url, "content": "\n".join(body).strip()}


def search_care_docs(question, top_k=3):
    if not question.strip():
        return []
    try:
        result = OpenAI().embeddings.create(model="text-embedding-3-small", input=question)
        vector = str(result.data[0].embedding)
        with psycopg.connect(os.environ["DB_URL"], connect_timeout=5) as conn:
            rows = conn.execute(
                "SELECT content, embedding <=> %s::vector AS distance "
                "FROM pet_docs ORDER BY distance LIMIT %s",
                (vector, top_k)).fetchall()
    except Exception as e:  # 검색이 실패해도 챗봇 서버는 계속 동작하게 한다
        print("검색 오류:", type(e).__name__)
        return []
    return [_parse(content) for content, distance in rows if distance <= MAX_DISTANCE]
