"""Plain keyword ranking (BM25), to catch exact wording that meaning-based search ranks too low."""
import math
import re
from collections import Counter

STOP = set("a an and any are at be before by can do does for from how i if in is it me my of on or that the "
           "their this to what when which who will with would you your at&t".split())


def words(text):
    found = re.findall(r"[a-z&]+", text.lower())
    return [w[:-1] if w.endswith("s") and len(w) > 3 else w for w in found if w not in STOP]


def best_matches(question, chunks, n=1):
    """The n chunks whose words best match the question. Rare words count for more."""
    docs = [Counter(words(c["heading"] + " " + c["text"])) for c in chunks]
    if not docs:
        return []
    average = sum(sum(d.values()) for d in docs) / len(docs)
    query = set(words(question))
    appears_in = {w: sum(w in d for d in docs) for w in query}

    def score(d):
        length = sum(d.values())
        return sum(math.log(1 + (len(docs) - appears_in[w] + 0.5) / (appears_in[w] + 0.5))
                   * d[w] * 2.5 / (d[w] + 1.5 * (0.25 + 0.75 * length / average))
                   for w in query if d[w])

    ranked = sorted(zip(map(score, docs), range(len(chunks))), reverse=True)
    return [chunks[i] for s, i in ranked[:n] if s > 0]
