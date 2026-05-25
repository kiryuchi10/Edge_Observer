from pydantic import BaseModel, Field


class FaceMeshPoint(BaseModel):
    id: int
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)


class FaceMeshPolygonIn(BaseModel):
    id: str
    label: str
    indices: list[int]
    category: str = "guide"


class BuildFaceMeshRequest(BaseModel):
    landmarks: list[FaceMeshPoint]
    polygons: list[FaceMeshPolygonIn]
    selected_polygon_ids: list[str]
    project_id: str | None = None
    video_id: str | None = None
    save_training_sample: bool = False
    refine_in_blender: bool = False
    export_format: str = "glb"


class RefineBlenderRequest(BaseModel):
    project_id: str
    object_id: str
    export_format: str = "glb"
    blender_path: str | None = None
