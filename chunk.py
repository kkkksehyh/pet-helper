from pathlib import Path

def load_chunks():
    chunks = []
    for file in Path("docs").glob("*.txt"):
        text = file.read_text(encoding="utf-8-sig")
        chunks += [c.strip() for c in text.split("\n\n") if c.strip()]
    return chunks

if __name__ == "__main__":
    for c in load_chunks():
        print(c)
        print("-----")