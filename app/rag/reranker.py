from typing import List
from langchain_core.documents import Document
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain.retrievers.document_compressors import CrossEncoderReranker
from langsmith import traceable

# Initialize CrossEncoder for Reranking
cross_encoder = HuggingFaceCrossEncoder(model_name="cross-encoder/ms-marco-MiniLM-L-6-v2")
compressor = CrossEncoderReranker(model=cross_encoder, top_n=4)

@traceable(name="cross_encoder_rerank")
def rerank(query: str, docs: List[Document]) -> List[Document]:
    """Re-rank the retrieved documents using a cross-encoder model."""
    # We use the compressor's compress_documents method which handles the scoring and sorting
    return compressor.compress_documents(docs, query)
