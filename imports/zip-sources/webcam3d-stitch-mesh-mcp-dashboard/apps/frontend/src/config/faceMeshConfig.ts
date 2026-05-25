export type FaceMeshPoint = { id: number; x: number; y: number };
export type FaceMeshPolygon = {
  id: string;
  label: string;
  indices: number[];
  category: "forehead" | "eye" | "nose" | "mouth" | "cheek" | "jaw" | "guide";
};

// Normalized demo landmarks. x/y are in [0,1] relative to the video frame.
// TODO: Replace these synthetic landmarks with MediaPipe Face Landmarker landmarks.
export const DEMO_FACE_POINTS: FaceMeshPoint[] = [
  { id: 0, x: 0.50, y: 0.18 }, { id: 1, x: 0.36, y: 0.26 }, { id: 2, x: 0.64, y: 0.26 },
  { id: 3, x: 0.30, y: 0.38 }, { id: 4, x: 0.43, y: 0.38 }, { id: 5, x: 0.57, y: 0.38 }, { id: 6, x: 0.70, y: 0.38 },
  { id: 7, x: 0.39, y: 0.47 }, { id: 8, x: 0.50, y: 0.48 }, { id: 9, x: 0.61, y: 0.47 },
  { id: 10, x: 0.32, y: 0.58 }, { id: 11, x: 0.44, y: 0.58 }, { id: 12, x: 0.56, y: 0.58 }, { id: 13, x: 0.68, y: 0.58 },
  { id: 14, x: 0.40, y: 0.70 }, { id: 15, x: 0.50, y: 0.74 }, { id: 16, x: 0.60, y: 0.70 },
  { id: 17, x: 0.28, y: 0.72 }, { id: 18, x: 0.72, y: 0.72 }, { id: 19, x: 0.50, y: 0.86 },
];

// Triangular/polygon regions drawn over the video. These are intentionally small
// clickable faces, similar to a mesh editor's face-selection mode.
export const DEMO_FACE_POLYGONS: FaceMeshPolygon[] = [
  { id: "forehead-center", label: "Forehead center", indices: [0, 1, 2], category: "forehead" },
  { id: "left-eye-upper", label: "Left eye upper", indices: [1, 3, 4], category: "eye" },
  { id: "right-eye-upper", label: "Right eye upper", indices: [2, 5, 6], category: "eye" },
  { id: "nose-bridge-left", label: "Nose bridge left", indices: [4, 7, 8], category: "nose" },
  { id: "nose-bridge-right", label: "Nose bridge right", indices: [5, 8, 9], category: "nose" },
  { id: "left-cheek", label: "Left cheek", indices: [3, 10, 11, 7], category: "cheek" },
  { id: "right-cheek", label: "Right cheek", indices: [6, 9, 12, 13], category: "cheek" },
  { id: "upper-mouth", label: "Upper mouth", indices: [11, 12, 8], category: "mouth" },
  { id: "lower-mouth", label: "Lower mouth", indices: [11, 14, 15, 16, 12], category: "mouth" },
  { id: "left-jaw", label: "Left jaw", indices: [10, 17, 19, 15, 14], category: "jaw" },
  { id: "right-jaw", label: "Right jaw", indices: [13, 16, 15, 19, 18], category: "jaw" },
];

export const FACE_OVERLAY_DEFAULTS = {
  showPoints: true,
  showLabels: false,
  showFill: true,
  selectable: true,
  lineWidth: 1.5,
  pointRadius: 3,
};
