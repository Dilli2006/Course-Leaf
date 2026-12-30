"""Compare retrieval with the same documents, encoder and questions."""

import json

from engine import ROOT, build_index, load_documents, retrieve


def experiment():
    docs = load_documents()
    questions = json.loads((ROOT / "tests/questions.json").read_text())
    for size, overlap in [(180, 0), (480, 80), (900, 140)]:
        index = build_index(docs, size, overlap)
        rows = []
        for q, src, phrase, _ in questions:
            if not phrase:
                continue
            hits = retrieve(index, q)
            ranks = [
                i
                for i, d in enumerate(hits, 1)
                if d.metadata["source"].startswith(src) and phrase.lower() in d.page_content.lower()
            ]
            rows.append(ranks[0] if ranks else None)
        print(size, overlap, index.index.ntotal, rows, flush=True)


if __name__ == "__main__":
    experiment()
