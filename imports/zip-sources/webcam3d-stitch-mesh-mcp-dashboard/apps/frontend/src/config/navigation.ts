import { Camera, GitCompare, Box, ShieldCheck, FileText, ScanFace } from "lucide-react";
import type { SidebarItem } from "../types/pipeline";

export const NAV_ITEMS: Array<{
  id: SidebarItem;
  label: string;
  description: string;
  icon: typeof Camera;
}> = [
  {
    id: "webcam",
    label: "Webcam / Stitch",
    description: "Record/upload video and extract frames.",
    icon: Camera,
  },
  {
    id: "faceMesh",
    label: "Face Mesh Overlay",
    description: "Show selectable polygon mesh over live video.",
    icon: ScanFace,
  },
  {
    id: "stitch",
    label: "Stitch Diagnostics",
    description: "Check keypoints, matches, and inlier quality.",
    icon: GitCompare,
  },
  {
    id: "mesh",
    label: "3D / Mesh",
    description: "Reconstruct, upload, preview, and command-generate meshes.",
    icon: Box,
  },
  {
    id: "validation",
    label: "Validation",
    description: "Quality score and reconstruction recommendations.",
    icon: ShieldCheck,
  },
  {
    id: "documents",
    label: "Documents",
    description: "Commands, workflow, and CAD export notes.",
    icon: FileText,
  },
];
