"""
RAG-based chat endpoints
"""
import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List

from ..services.core.rag_indexer import build_index
from ..services.core.rag_retriever import load_index, retrieve, get_index_stats
from ..services.responder import draft_reply

router = APIRouter()

class ChatRequest(BaseModel):
    query: str

def ensure_index() -> Dict[str, Any]:
    """
    Ensure document index is loaded and cached
    
    Returns:
        Index status information
    """
    try:
        # Check if index is already loaded
        stats = get_index_stats()
        if stats.get("status") == "loaded":
            return stats
        
        # Build new index
        papers_root = os.getenv("PAPERS_ROOT", "/app/papers")
        
        if not os.path.exists(papers_root):
            return {
                "status": "error",
                "message": f"Papers directory not found: {papers_root}"
            }
        
        # Build and load index
        index_data = build_index(papers_root)
        load_index(index_data)
        
        return {
            "status": "built",
            "total_documents": len(index_data.get("documents", [])),
            "total_chunks": len(index_data.get("chunks", [])),
            "papers_root": papers_root
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }

@router.post("/")
async def chat(request: ChatRequest) -> Dict[str, Any]:
    """
    RAG-based chat endpoint
    
    Args:
        request: Chat request with query field
        
    Returns:
        Dict with answer and evidence sources
    """
    try:
        if not request.query or len(request.query.strip()) == 0:
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        # Ensure index is loaded
        index_status = ensure_index()
        if index_status.get("status") == "error":
            raise HTTPException(status_code=500, detail=index_status.get("message"))
        
        # Retrieve relevant documents
        evidences = retrieve(request.query, top_k=5)
        
        # Generate response
        response = await draft_reply(request.query, evidences)
        
        return {
            "query": request.query,
            "answer": response["answer"],
            "evidences": [
                {
                    "text": ev["text"][:200] + "..." if len(ev["text"]) > 200 else ev["text"],
                    "path": ev["path"],
                    "score": ev["score"]
                }
                for ev in evidences
            ],
            "index_status": index_status,
            "status": "success"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat request: {str(e)}")

@router.get("/index-status")
async def get_index_status() -> Dict[str, Any]:
    """
    Get current index status
    
    Returns:
        Index status and statistics
    """
    try:
        status = ensure_index()
        return status
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }