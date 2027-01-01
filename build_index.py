"""Step 2. Embed every home-internet piece and store it in ChromaDB.

Run:  python build_index.py     (re-run any time you re-run split.py)
"""
import chromadb

import common

def main():
    chunks = [c for c in common.load_chunks() if common.in_scope(c)]
    db = chromadb.PersistentClient(path=common.DB_DIR)
    if common.COLLECTION in [c.name for c in db.list_collections()]:
        db.delete_collection(common.COLLECTION)
    collection = db.create_collection(common.COLLECTION, metadata={"hnsw:space": "cosine"})

    for start in range(0, len(chunks), 100):
        batch = chunks[start:start + 100]
        texts = [f"{c['title']} - {c['section']} {c['heading']}\n{c['text']}" for c in batch]
        collection.add(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            embeddings=common.embed(texts),
            metadatas=[{k: c[k] for k in ("doc", "title", "section", "heading", "page")} for c in batch],
        )
        print(f"indexed {start + len(batch)} of {len(chunks)}")


if __name__ == "__main__":
    main()
