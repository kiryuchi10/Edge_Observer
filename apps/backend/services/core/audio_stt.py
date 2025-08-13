"""
Speech-to-Text service with dummy implementation
"""
import tempfile
import os
from typing import Dict, List, Any

async def transcribe(audio_bytes: bytes) -> Dict[str, Any]:
    """
    Transcribe audio bytes to text
    
    Args:
        audio_bytes: Audio file bytes
        
    Returns:
        Dict with text, segments, and language
    """
    try:
        # Save audio to temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
            temp_file.write(audio_bytes)
            temp_path = temp_file.name
        
        # Dummy implementation - replace with actual STT model
        result = {
            "text": "This is a dummy transcription of the uploaded audio file. In production, this would contain the actual speech-to-text output.",
            "segments": [
                {
                    "start": 0.0,
                    "end": 5.0,
                    "text": "This is a dummy transcription"
                },
                {
                    "start": 5.0,
                    "end": 10.0,
                    "text": "of the uploaded audio file."
                }
            ],
            "lang": "en"
        }
        
        # Clean up temp file
        os.unlink(temp_path)
        
        return result
        
    except Exception as e:
        return {
            "text": f"Error processing audio: {str(e)}",
            "segments": [],
            "lang": "unknown"
        }