"""Evidence-first hybrid policy retrieval with optional BM25 and TF-IDF fallback."""
from pathlib import Path
import re, math
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

POLICY_DIR=Path(__file__).resolve().parents[2]/"data"/"policies"
def load_chunks():
    chunks=[]
    for path in sorted(POLICY_DIR.glob("*.md")):
        text=path.read_text(encoding="utf-8")
        for i,part in enumerate([p.strip() for p in text.split("\n\n") if p.strip()]):
            chunks.append({"source":path.name,"chunk":i+1,"text":part})
    return chunks
def retrieve(query, top_k=4):
    docs=load_chunks()
    if not docs: return []
    corpus=[d["text"] for d in docs]
    tf=TfidfVectorizer(stop_words="english").fit_transform([query]+corpus)
    scores=cosine_similarity(tf[0:1],tf[1:]).ravel()
    try:
        from rank_bm25 import BM25Okapi
        tok=lambda x: re.findall(r"\w+",x.lower())
        bm=BM25Okapi([tok(x) for x in corpus]).get_scores(tok(query))
        bmmax=max(bm) if len(bm) else 1
        scores2=[float(x)/(max(scores) or 1)*0.5+float(y)/(bmmax or 1)*0.5 for x,y in zip(scores,bm)]
    except ImportError: scores2=list(scores)
    ranked=sorted(zip(docs,scores2),key=lambda x:x[1],reverse=True)[:top_k]
    return [{"source":d["source"],"chunk":d["chunk"],"text":d["text"],"score":round(float(s),4)} for d,s in ranked if s>0]
def retrieval_metrics(results, expected_sources, k=3):
    retrieved=[r["source"] for r in results[:k]]
    recall=len(set(retrieved)&set(expected_sources))/max(1,len(set(expected_sources)))
    rr=next((1/(i+1) for i,x in enumerate(retrieved) if x in expected_sources),0)
    return {"recall_at_k":recall,"reciprocal_rank":rr}
