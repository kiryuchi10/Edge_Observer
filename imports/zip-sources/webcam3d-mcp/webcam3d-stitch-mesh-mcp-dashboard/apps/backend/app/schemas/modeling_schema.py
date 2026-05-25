from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class ModelingCommandRequest(BaseModel):
    command: str = Field(..., description="Natural command such as 'make circle radius 2' or 'make cube size 1'")
    project_id: Optional[str] = None
    export_format: str = "obj"

class PrimitiveRequest(BaseModel):
    primitive: str
    project_id: Optional[str] = None
    radius: float = 1.0
    height: float = 0.2
    width: float = 1.0
    depth: float = 1.0
    size: float = 1.0
    segments: int = 64
    export_format: str = "obj"

class ModelingResponse(BaseModel):
    project_id: str
    object_id: str
    primitive: str
    command: str
    files: Dict[str, str]
    metrics: Dict[str, Any]
    notes: List[str] = []
