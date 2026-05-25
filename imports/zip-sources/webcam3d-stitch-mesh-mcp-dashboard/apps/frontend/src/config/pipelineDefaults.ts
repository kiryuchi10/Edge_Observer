// Pipeline defaults are intentionally conservative.
// 너무 많은 프레임을 처음부터 처리하면 OpenCV/Open3D 단계가 느려질 수 있습니다.

export const PIPELINE_DEFAULTS = {
  frameInterval: 10,
  maxFrames: 60,
  featureType: "SIFT",
  meshDepth: 8,
  voxelSize: 0.02,
  blurFilterEnabled: true,
  blurThreshold: 80,
  duplicateFilterEnabled: false,
  reconstructionMode: "sparse_sfm",
};

export const QUICK_COMMANDS = [
  "make circle radius 2",
  "make cube size 1.5",
  "make cylinder radius 1 height 3",
  "make sphere radius 1",
  "make ring radius 2 tube 0.15",
];
