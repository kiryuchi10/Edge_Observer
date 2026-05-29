from pydantic import BaseModel, Field


class ExtractFramesRequest(BaseModel):
    video_id: str
    frame_interval: int = Field(default=10, ge=1)
    max_frames: int = Field(default=80, ge=1, le=1000)


class ReconstructRequest(BaseModel):
    video_id: str
    feature_type: str = "SIFT"
    max_frames: int = Field(default=40, ge=2, le=1000)
    mesh_depth: int = Field(default=8, ge=1, le=12)
    voxel_size: float = Field(default=0.02, gt=0, le=1.0)

# TODO:
# - Add reconstruction_mode: sparse_sfm / colmap / depth / aruco.
# - Add custom camera intrinsic K input.
# - Add ArUco marker size input.
