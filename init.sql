-- Create vector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create documents table
CREATE TABLE IF NOT EXISTS documents (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  content text,
  metadata jsonb,
  embedding vector(384)
);

-- Add a Full Text Search (FTS) column to the documents table
ALTER TABLE documents 
ADD COLUMN IF NOT EXISTS fts tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED;

-- Create an index to make keyword searches blazing fast
CREATE INDEX IF NOT EXISTS documents_fts_idx ON documents USING GIN (fts);

-- Create the Hybrid Search function using Reciprocal Rank Fusion (RRF)
CREATE OR REPLACE FUNCTION hybrid_search(
  query_text text,
  query_embedding vector(384),
  match_count int DEFAULT 20,
  filter jsonb DEFAULT '{}'
)
RETURNS TABLE (
  id uuid,
  content text,
  metadata jsonb,
  embedding jsonb,
  similarity float
)
LANGUAGE plpgsql
AS $$
#variable_conflict use_column
BEGIN
  RETURN QUERY
  WITH full_text AS (
    SELECT documents.id, 
           row_number() OVER (ORDER BY ts_rank(fts, websearch_to_tsquery('english', query_text)) DESC) AS rank_ix
    FROM documents
    WHERE fts @@ websearch_to_tsquery('english', query_text)
      AND metadata @> filter
    LIMIT LEAST(match_count, 100)
  ),
  semantic AS (
    SELECT documents.id, 
           row_number() OVER (ORDER BY documents.embedding <=> query_embedding) AS rank_ix
    FROM documents
    WHERE metadata @> filter
    LIMIT LEAST(match_count, 100)
  )
  SELECT documents.id,
         documents.content,
         documents.metadata,
         (documents.embedding::text)::jsonb as embedding,
         (COALESCE(1.0 / (60 + full_text.rank_ix), 0.0) +
          COALESCE(1.0 / (60 + semantic.rank_ix), 0.0))::float AS similarity
  FROM documents
  JOIN (
    SELECT COALESCE(full_text.id, semantic.id) AS id
    FROM full_text
    FULL OUTER JOIN semantic ON full_text.id = semantic.id
  ) ranked ON documents.id = ranked.id
  ORDER BY similarity DESC
  LIMIT match_count;
END;
$$;
