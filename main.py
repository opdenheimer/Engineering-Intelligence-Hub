import os
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import traceback

# Initialize FastAPI app
app = FastAPI(title="Engineering Intelligence Hub")

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    answer: str
    sources: list[str]

# API Endpoints
@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        from rag import get_chat_response
        result = get_chat_response(request.query)
        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"]
        )
    except Exception as e:
        print(f"Error in RAG pipeline: {e}")
        traceback.print_exc()
        return ChatResponse(
            answer=f"An error occurred while connecting to the RAG pipeline: {str(e)}",
            sources=[]
        )

@app.post("/api/ingest")
async def ingest_endpoint(file: UploadFile = File(...)):
    if not file.filename.endswith(('.txt', '.md', '.pdf')):
        raise HTTPException(status_code=400, detail="Only .txt, .md, and .pdf files are supported.")
    
    try:
        from rag import ingest_document
        import io
        content = await file.read()
        
        text_content = ""
        if file.filename.endswith('.pdf'):
            import pypdf
            pdf_reader = pypdf.PdfReader(io.BytesIO(content))
            for page in pdf_reader.pages:
                text_content += page.extract_text() + "\n\n"
        else:
            text_content = content.decode('utf-8')
        
        # We simulate the file path using the uploaded filename
        chunks_added = ingest_document(file.filename, text_content)

        
        return {"message": f"Successfully ingested {file.filename} into {chunks_added} chunks."}
    except Exception as e:
        print(f"Error ingesting document: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

# Mount the static directory to serve the frontend UI
# This MUST be the last route added so it doesn't override API routes
static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8181, reload=True)
