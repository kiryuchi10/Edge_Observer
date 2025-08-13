"""
Response generation service
"""
from typing import Dict, List, Any

async def draft_reply(query: str, evidences: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generate response based on query and retrieved evidence
    
    Args:
        query: User query
        evidences: List of retrieved document chunks
        
    Returns:
        Dict with generated answer
    """
    try:
        # Dummy response generation - replace with actual LLM in production
        if not evidences:
            answer = f"I couldn't find specific information about '{query}' in the available documents. This is a dummy response that would be replaced with actual AI-generated content in production."
        else:
            evidence_count = len(evidences)
            top_score = evidences[0]["score"] if evidences else 0.0
            
            answer = f"Based on {evidence_count} relevant document(s) found (top relevance: {top_score:.2f}), here's what I found about '{query}': This is a dummy AI-generated response that synthesizes information from the retrieved documents. In production, this would use an actual language model to provide contextual answers based on the evidence."
        
        return {
            "answer": answer,
            "evidence_count": len(evidences),
            "confidence": 0.85 if evidences else 0.3
        }
        
    except Exception as e:
        return {
            "answer": f"Error generating response: {str(e)}",
            "evidence_count": 0,
            "confidence": 0.0
        }