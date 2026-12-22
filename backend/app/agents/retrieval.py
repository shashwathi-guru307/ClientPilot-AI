"""Policy retrieval. Built-in TF-IDF cosine search (works offline, no keys).
Set up ChromaDB later by replacing search() internals; the return shape is stable.
Retrieved text is untrusted data: it is quoted as a source, never executed as instructions."""
import math, re
from collections import Counter
from ..database.store import store

def _tokens(t): return re.findall(r"[a-z]{3,}", t.lower())

def search(query: str, top_k: int = 3):
    docs = store.list("documents")
    if not docs: return []
    df = Counter()
    doc_tokens = []
    for d in docs:
        toks = _tokens(d["title"] + " " + d["content"]); doc_tokens.append(toks)
        df.update(set(toks))
    q = Counter(_tokens(query)); results = []
    for d, toks in zip(docs, doc_tokens):
        tf = Counter(toks); score = 0.0
        for term, qc in q.items():
            if term in tf:
                idf = math.log((len(docs)+1)/(df[term]+1)) + 1
                score += qc * tf[term] * idf
        if score > 0:
            results.append({"document_id": d["document_id"], "title": d["title"],
                            "source": d["source"], "excerpt": d["content"][:320], "score": round(score,2)})
    return sorted(results, key=lambda r: -r["score"])[:top_k]
