"""Small hybrid retriever: BM25 lexical ranking + Chroma dense retrieval.

The corpus is intentionally limited to the policy documents under data/policies.
"""
from pathlib import Path
from rank_bm25 import BM25Okapi
from langchain_core.documents import Document
from langchain_chroma import Chroma
from app.settings import settings
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from app.settings import settings

POLICY_DIR = Path("data/policies")

def load_policy_docs() -> list[Document]:
    docs=[]
    for path in sorted(POLICY_DIR.glob("*.md")):
        docs.append(Document(page_content=path.read_text(encoding="utf-8"), metadata={"source": path.name}))
    return docs

class HybridPolicyRetriever:
    def __init__(self):
        self.docs = load_policy_docs()
        self.bm25 = BM25Okapi([d.page_content.lower().split() for d in self.docs]) if self.docs else None
        self.vectorstore = None
        try:
            embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)
            self.vectorstore = Chroma.from_documents(self.docs, embeddings, persist_directory=settings.chroma_path) if self.docs else None
        except Exception:
            self.vectorstore = None

    def retrieve(self, query: str, k: int = 4) -> list[Document]:
        if not self.docs:
            return []
        scores = self.bm25.get_scores(query.lower().split()) if self.bm25 else []
        lexical = [self.docs[i] for i in sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]]
        dense = []
        if self.vectorstore:
            try:
                dense = [doc for doc, score in self.vectorstore.similarity_search_with_relevance_scores(query, k=k) if score >= 0.25]
            except Exception:
                dense = []
        if (not scores or max(scores, default=0) <= 0) and not dense:
            return []
        # Reciprocal-rank fusion; preserve source metadata and deduplicate.
        fused: dict[str, tuple[float, Document]] = {}
        for ranking in (lexical, dense):
            for rank, doc in enumerate(ranking, start=1):
                key = doc.metadata.get("source", "")
                old = fused.get(key, (0.0, doc))
                fused[key] = (old[0] + 1/(60+rank), doc)
        return [v[1] for v in sorted(fused.values(), key=lambda x: x[0], reverse=True)[:k]]
