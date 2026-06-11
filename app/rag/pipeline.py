from typing import Dict, Any
from langsmith import traceable
from .retrieval import hybrid_search
from .reranker import rerank
from .generator import generate_answer

@traceable(name="rag_pipeline")
def run_rag_pipeline(query: str) -> Dict[str, Any]:
    """Orchestrates the entire RAG pipeline from retrieval to generation."""
    # 1. Retrieve initial candidate documents
    docs = hybrid_search(query)
    
    # 2. Re-rank documents to get the most relevant top_n
    top_docs = rerank(query, docs)
    
    # 3. Generate the final answer using the top documents
    answer = generate_answer(query, top_docs)
    
    return answer
