import io
import pypdf
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from app.rag.config import vector_store

def ingest_file(filename: str, file_content: bytes):
    # 1. Parsing
    text_content = ""
    if filename.endswith('.pdf'):
        pdf_reader = pypdf.PdfReader(io.BytesIO(file_content))
        for page in pdf_reader.pages:
            text_content += page.extract_text() + "\n\n"
    else:
        text_content = file_content.decode('utf-8')
    
    # 2. Chunking
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    docs = text_splitter.split_documents([Document(page_content=text_content, metadata={"source": filename})])
    
    # 3. Storage
    vector_store.add_documents(docs)
    return len(docs)
