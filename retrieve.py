"""Step 3. Find the pieces that bear on a question.

1. Pick which version of the agreement applies.
2. Search that agreement.
3. Follow the chain: search every document the agreement names, and every document those name.
"""
from datetime import date

import chromadb

import common
from keyword_search import best_matches

NEW_FOR_TRANSACTIONS = date(2026, 9, 1)   # both dates come from AT&T's FAQ
NEW_FOR_EVERYONE = date(2026, 11, 1)


def applicable_agreement(as_of, changed_service_on=None):
    """'csa' (current) or 'csa_prior' for a question about the date as_of.

    changed_service_on: date the customer last got or changed a service, if known.
    """
    if as_of >= NEW_FOR_EVERYONE:
        return "csa"
    if changed_service_on and NEW_FOR_TRANSACTIONS <= changed_service_on <= as_of:
        return "csa"
    return "csa_prior"


def chains(root, references):
    """Shortest reference path from the agreement to each document it leads to.

    Returns {doc_id: [(from_doc, section), ...]}, nearest documents first.
    """
    paths, queue = {root: []}, [root]
    while queue:
        here = queue.pop(0)
        for ref in references:
            to = ref["to"]
            if ref["from"] == here and to not in paths and to not in ("csa", "csa_prior"):
                paths[to] = paths[here] + [(here, ref["sections"][0])]
                queue.append(to)
    del paths[root]
    return paths


def search(collection, vector, keywords, chunks, doc, n):
    """The n closest pieces by meaning, plus the two best keyword matches. Very short documents come whole."""
    found = collection.query(query_embeddings=[vector], n_results=n, where={"doc": doc})
    pieces = [{**meta, "id": i, "text": text} for i, text, meta in
              zip(found["ids"][0], found["documents"][0], found["metadatas"][0])]
    in_doc = [c for c in chunks if c["doc"] == doc and common.in_scope(c)]
    have = {p["id"] for p in pieces}
    extra = in_doc if len(in_doc) <= 4 else best_matches(keywords, in_doc, 2)
    pieces += [c for c in extra if c["id"] not in have]
    return pieces


def retrieve(question, as_of=None, changed_service_on=None, compare_versions=False):
    agreement = applicable_agreement(as_of or date.today(), changed_service_on)
    collection = chromadb.PersistentClient(path=common.DB_DIR).get_collection(common.COLLECTION)
    vector = common.embed([question])[0]
    references = common.load_references()
    chunks = common.load_chunks()
    titles = {c["doc"]: c["title"] for c in chunks}
    keywords = f"{question} {common.contract_wording(question)}"

    def find(doc, n):
        return search(collection, vector, keywords, chunks, doc, n)

    pieces = [{**p, "chain": "The agreement itself"} for p in find(agreement, 6)]

    if compare_versions:
        other = "csa_prior" if agreement == "csa" else "csa"
        pieces += [{**p, "chain": "Other version, for comparison only"}
                   for p in find(other, 4)]

    paths = chains(agreement, references)
    for doc, path in paths.items():
        if doc not in titles:
            continue                      # named, but we never collected it
        chain = " > ".join(f"{titles[d]} §{s}" if s[:1].isdigit() else f"{titles[d]} ({s})" for d, s in path)
        pieces += [{**p, "chain": f"Named by: {chain}"} for p in find(doc, 2)]

    pieces += [{**p, "chain": "AT&T's explanation; not part of the agreement"}
               for p in find("csa_faq", 2)]

    missing = sorted(doc for doc in paths if doc not in titles)
    return agreement, pieces, missing
