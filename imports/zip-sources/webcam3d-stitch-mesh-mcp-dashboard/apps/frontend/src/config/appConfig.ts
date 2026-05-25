// Centralized frontend configuration.
// 목적: API 주소, WebSocket 주소, 기본 UI 설정을 한 곳에서 관리합니다.
// TODO: 배포 시 VITE_API_BASE_URL, VITE_WS_BASE_URL을 Netlify/Render 환경변수로 분리하세요.

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const WS_BASE_URL =
  import.meta.env.VITE_WS_BASE_URL || API_BASE_URL.replace(/^http/, "ws");

export const APP_CONFIG = {
  appName: "Webcam3D Reconstruction Studio",
  appShortName: "Webcam3D",
  apiBaseUrl: API_BASE_URL,
  wsBaseUrl: WS_BASE_URL,
  defaultFrameInterval: 10,
  defaultMaxFrames: 60,
  defaultFeatureType: "SIFT",
  defaultMeshDepth: 8,
  defaultVoxelSize: 0.02,
  supportedVideoExtensions: [".mp4", ".mov", ".avi", ".webm"],
  supportedMeshExtensions: [".obj", ".ply", ".stl"],
};
