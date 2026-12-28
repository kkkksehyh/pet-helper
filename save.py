import os
import psycopg
from dotenv import load_dotenv
from openai import OpenAI
from chunk import load_chunks

load_dotenv(override=True)                # .env에서 키와 DB 주소 읽기
client = OpenAI()            # OpenAI 사용 준비

with psycopg.connect(os.environ["DB_URL"]) as conn:      # DB 접속
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")  # 벡터 기능 켜기
    conn.execute("""CREATE TABLE IF NOT EXISTS pet_docs (
        id serial PRIMARY KEY, content text, embedding vector(1536))""")  # 표 만들기
    conn.execute("DELETE FROM pet_docs")                   # 이전 내용 비우기
    for chunk in load_chunks():                            # 덩어리를 하나씩
        result = client.embeddings.create(model="text-embedding-3-small", input=chunk)  # 숫자로 변환
        conn.execute("INSERT INTO pet_docs (content, embedding) VALUES (%s, %s::vector)",
                     (chunk, str(result.data[0].embedding)))  # DB에 저장
print("저장 완료")