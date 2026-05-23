"""
File ingestion endpoints for multimodal processing
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Dict, Any
import tempfile
import os

from ..services.core.audio_stt import transcribe
from ..services.core.audio_emotion import predict_emotion_from_wav
from ..services.core.image_ocr import run_ocr

router = APIRouter()

@router.post("/upload-audio")
async def upload_audio(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Upload and process audio file for STT and emotion analysis
    
    Returns:
        Dict with STT text and emotion analysis results
    """
    try:
        # Validate file type
        if not file.content_type or not file.content_type.startswith('audio/'):
            raise HTTPException(status_code=400, detail="File must be an audio file")
        
        # Read file bytes
        audio_bytes = await file.read()
        
        # Process with STT
        stt_result = await transcribe(audio_bytes)
        
        # Process with emotion analysis
        emotion_result = await predict_emotion_from_wav(audio_bytes)
        
        return {
            "filename": file.filename,
            "stt": stt_result,
            "emotion": emotion_result,
            "status": "success"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing audio: {str(e)}")

@router.post("/upload-image")
async def upload_image(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Upload and process image file for OCR
    
    Returns:
        Dict with OCR text extraction results
    """
    try:
        # Validate file type
        if not file.content_type or not file.content_type.startswith('image/'):
            raise HTTPException(status_code=400, detail="File must be an image file")
        
        # Read file bytes
        image_bytes = await file.read()
        
        # Process with OCR
        ocr_result = await run_ocr(image_bytes)
        
        return {
            "filename": file.filename,
            "ocr": ocr_result,
            "status": "success"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")