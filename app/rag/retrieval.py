from app.rag.config import engine, embeddings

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

# Instantiate the retriever singleton to be used by the pipeline
hybrid_retriever = PostgresHybridRetriever(engine=engine, embeddings=embeddings, match_count=20)

@traceable(name="hybrid_retrieval")
def hybrid_search(query: str) -> List[Document]:
    """Execute hybrid search against Postgres using pgvector."""
    # We call invoke on the retriever so it correctly integrates with LangChain's internal tracing if needed,
    # but our custom @traceable decorator will explicitly capture the inputs/outputs in LangSmith.
    return hybrid_retriever.invoke(query)
