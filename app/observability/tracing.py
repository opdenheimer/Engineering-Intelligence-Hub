import os

def setup_langsmith():
    """Initializes LangSmith tracing by setting the required environment variables."""
   
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    if "LANGCHAIN_PROJECT" not in os.environ:
        os.environ["LANGCHAIN_PROJECT"] = "eng-intelligence-hub"
    
    print("LangSmith Observability Tracing Enabled: True")
