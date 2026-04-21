class FrameSampler:
    """Lightweight frame sampler policy for edge runtime."""

    def __init__(self, sample_fps: float = 1.0) -> None:
        self.sample_fps = sample_fps

    def should_sample(self, frame_index: int, source_fps: float) -> bool:
        if source_fps <= 0 or self.sample_fps <= 0:
            return False
        stride = max(int(source_fps / self.sample_fps), 1)
        return frame_index % stride == 0
