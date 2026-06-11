import os
from dotenv import load_dotenv
from typing import List, Dict, Any
from langchain_community.llms import Ollama
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from langsmith import traceable

load_dotenv()

# Initialize Local LLM (Ollama)
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
llm = Ollama(model="qwen2:0.5b", temperature=0.1, base_url=OLLAMA_BASE_URL)

system_prompt = (
    "You are an expert Engineering Intelligence Assistant. "
    "Use the following pieces of retrieved context to answer the user's question about the codebase, architecture, or incident reports. "
    "If you don't know the answer, just say that you don't know, don't try to make up an answer. "
    "Always reference the specific context provided.\n\n"
    "{context}"
)

prompt_template = ChatPromptTemplate.from_messages([
    ("system", system_prompt),
    ("human", "{input}"),
])

def build_prompt(query: str, context: List[Document]) -> str:
    """Helper to format the prompt string with context."""
    # Combine the document content into a single string
    context_str = "\n\n".join([doc.page_content for doc in context])
    # Format the messages using the ChatPromptTemplate
    messages = prompt_template.format_messages(context=context_str, input=query)
    # The Ollama wrapper expects a single string prompt or a list of messages. 
    # For a simple string return, we can just extract the content.
    # Actually, the base Ollama model takes a string prompt. 
    prompt_str = "\n".join([msg.content for msg in messages])
    return prompt_str

@traceable(name="llm_generation")
def generate_answer(query: str, context: List[Document]) -> Dict[str, Any]:
    """Generates the final answer using the LLM and the retrieved context."""
    prompt = build_prompt(query, context)
    
    # Invoke the LLM
    answer = llm.invoke(prompt)
    
    # Extract sources for the API response
    sources = list(set([doc.metadata.get("source", "Unknown") for doc in context]))
    
    return {
        "answer": answer,
        "sources": sources
    }
