"""
Image OCR service with dummy implementation
"""
from typing import Dict, List, Any

async def run_ocr(image_bytes: bytes) -> Dict[str, Any]:
    """
    Extract text from image bytes using OCR
    
    Args:
        image_bytes: Image file bytes
        
    Returns:
        Dict with extracted text and bounding boxes
    """
    try:
        # Dummy implementation - replace with actual OCR model (PaddleOCR, Tesseract, etc.)
        result = {
            "text": "This is dummy OCR text extracted from the uploaded image. In production, this would contain the actual text recognition results from the image.",
            "boxes": [
                {
                    "text": "This is dummy OCR text",
                    "bbox": [10, 10, 200, 30],
                    "confidence": 0.95
                },
                {
                    "text": "extracted from the uploaded image.",
                    "bbox": [10, 40, 250, 60],
                    "confidence": 0.92
                }
            ],
            "confidence": 0.93
        }
        
        return result
        
    except Exception as e:
        return {
            "text": f"Error processing image: {str(e)}",
            "boxes": [],
            "confidence": 0.0
        }