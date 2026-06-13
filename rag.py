import os
from dotenv import load_dotenv
from langchain_community.llms import Ollama
from langchain_huggingface import HuggingFaceEmbeddings
from sqlalchemy import create_engine, text
from langchain_postgres import PGVector
from langchain.chains import create_retrieval_chain
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.retrievers import BaseRetriever
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain.retrievers.document_compressors import CrossEncoderReranker
from langchain.retrievers import ContextualCompressionRetriever
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from typing import List, Any

load_dotenv()

# Initialize Postgres Engine
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+psycopg2://postgres:password@localhost:5432/engineering_hub")
engine = create_engine(DATABASE_URL)

# 1. Initialize Local Embeddings (HuggingFace)
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# 2. Initialize Vector Store connection for ingestion
# PGVector handles table creation automatically if it doesn't exist (though we use init.sql for hybrid setup)
vector_store = PGVector(
    embeddings=embeddings,
    collection_name="documents",
    connection=engine,
    use_jsonb=True,
)

# 2.5 Create Custom Hybrid Retriever for direct Postgres
class PostgresHybridRetriever(BaseRetriever):
    engine: Any
    embeddings: Any
    match_count: int = 20
    
    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> List[Document]:
        query_embedding = self.embeddings.embed_query(query)
        
        # Execute raw SQL for hybrid search
        with self.engine.connect() as conn:
            stmt = text("""
                SELECT content, metadata 
                FROM hybrid_search(:query_text, :query_embedding::vector(384), :match_count)
            """)
            result = conn.execute(stmt, {
                "query_text": query,
                "query_embedding": str(query_embedding),
                "match_count": self.match_count
            })
            
            docs = []
            for row in result:
                docs.append(Document(page_content=row[0], metadata=row[1]))
            return docs

hybrid_retriever = PostgresHybridRetriever(engine=engine, embeddings=embeddings, match_count=20)

# Initialize CrossEncoder for Reranking
cross_encoder = HuggingFaceCrossEncoder(model_name="cross-encoder/ms-marco-MiniLM-L-6-v2")
compressor = CrossEncoderReranker(model=cross_encoder, top_n=4)
compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor, base_retriever=hybrid_retriever
)

# 3. Initialize Local LLM (Ollama)
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
llm = Ollama(model="qwen2:0.5b", temperature=0.1, base_url=OLLAMA_BASE_URL)

# 4. Create RAG prompt
system_prompt = (
    "You are an expert Engineering Intelligence Assistant. "
    "Use the following pieces of retrieved context to answer the user's question about the codebase, architecture, or incident reports. "
    "If you don't know the answer, just say that you don't know, don't try to make up an answer. "
    "Always reference the specific context provided.\n\n"
    "{context}"
)
prompt = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}"),
])

# 5. Create Retrieval Chain
def get_chat_response(query: str):
    # Use the advanced retrieve & re-rank pipeline
    question_answer_chain = create_stuff_documents_chain(llm, prompt)
    rag_chain = create_retrieval_chain(compression_retriever, question_answer_chain)
    
    response = rag_chain.invoke({"input": query})
    
    # Extract sources from the retrieved documents
    source_documents = response.get("context", [])
    sources = list(set([doc.metadata.get("source", "Unknown") for doc in source_documents]))
    
    return {
        "answer": response["answer"],
        "sources": sources
    }

def ingest_document(file_path: str, content: str):
    """Utility function to chunk and ingest a document into Supabase."""
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_core.documents import Document
    
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    docs = text_splitter.split_documents([Document(page_content=content, metadata={"source": file_path})])
    
    vector_store.add_documents(docs)
    return len(docs)
