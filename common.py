"""Settings and small helpers shared by the other scripts."""
import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

CHAT_MODEL = os.getenv("CHAT_MODEL", "gpt-5.6-luna")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-small")
DB_DIR = "chroma_db"
COLLECTION = "service_terms"


# The agreement also covers wireless, prepaid and phone. This prototype is about home internet,
# so from the two agreements we keep the General Terms (section 1) and Internet Terms (section 6).
def in_scope(chunk):
    return chunk["doc"] not in ("csa", "csa_prior") or chunk["section"].startswith(("1.", "6."))


def load_chunks():
    with open("data/chunks.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_references():
    return json.loads(Path("data/references.json").read_text(encoding="utf-8"))


def contract_wording(question):
    """Ask the model for the words a contract would use, to help the keyword search.

    People ask "how long do I have to bring a claim"; contracts say "must commence within one year".
    """
    from openai import OpenAI
    response = OpenAI(timeout=60).chat.completions.create(
        model=CHAT_MODEL,
        messages=[{"role": "system", "content": "Give at most 8 words or short phrases that the one clause answering the "
                   "user's question would use in consumer terms of service. Only words specific to that clause, "
                   "no general legal words. One line."},
                  {"role": "user", "content": question}],
        max_completion_tokens=1000,
    )
    return response.choices[0].message.content


def embed(texts):
    """Turn a list of strings into a list of vectors."""
    from openai import OpenAI
    client = OpenAI(timeout=60)
    result = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in result.data]
