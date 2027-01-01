"""Step 6. Run the test questions.

Run:  python evaluate.py
Scores retrieval automatically (did the expected sections come back?) and writes the answers to
results.csv so you can mark each one right or wrong by hand.
"""
import csv
import json
from datetime import date

from answer import answer


def matches(piece, expected):
    doc, _, section = expected.partition(" ")
    found = piece["section"]
    return piece["doc"] == doc and (not section or found == section or found.startswith(section + "."))


def main():
    with open("questions.json", encoding="utf-8") as f:
        tests = json.load(f)
    rows, hit_total, expected_total = [], 0, 0
    for t in tests:
        options = {"as_of": date.fromisoformat(t["as_of"])} if "as_of" in t else {}
        text, pieces, _ = answer(t["question"], **options)
        hits = [e for e in t["expect"] if any(matches(p, e) for p in pieces)]
        missed = [e for e in t["expect"] if e not in hits]
        hit_total += len(hits)
        expected_total += len(t["expect"])
        rows.append({"id": t["id"], "question": t["question"], "good_answer": t["good_answer"],
                     "answer": text, "sections_missed": "; ".join(missed), "correct (y/n)": ""})
        print(f"Q{t['id']}: found {len(hits)}/{len(t['expect'])}", f"missed {missed}" if missed else "")
    with open("results.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Retrieval: {hit_total}/{expected_total} expected sections. Answers are in results.csv")


if __name__ == "__main__":
    main()
