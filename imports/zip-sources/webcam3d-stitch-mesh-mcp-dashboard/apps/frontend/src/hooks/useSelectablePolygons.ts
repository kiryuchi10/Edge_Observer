import { useCallback, useMemo, useState } from "react";
import type { FaceMeshPoint, FaceMeshPolygon } from "../config/faceMeshConfig";

export type CanvasPoint = { x: number; y: number };

function pointInPolygon(point: CanvasPoint, polygon: CanvasPoint[]) {
  // Ray-casting point-in-polygon test.
  // Counts how many times a horizontal ray from the point crosses polygon edges.
  // Odd crossings = inside, even crossings = outside.
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i].x, yi = polygon[i].y;
    const xj = polygon[j].x, yj = polygon[j].y;
    const intersects = yi > point.y !== yj > point.y &&
      point.x < ((xj - xi) * (point.y - yi)) / (yj - yi + Number.EPSILON) + xi;
    if (intersects) inside = !inside;
  }
  return inside;
}

export function useSelectablePolygons() {
  const [selectedPolygonIds, setSelectedPolygonIds] = useState<string[]>([]);
  const [hoveredPolygonId, setHoveredPolygonId] = useState<string | null>(null);

  const isSelected = useCallback(
    (id: string) => selectedPolygonIds.includes(id),
    [selectedPolygonIds]
  );

  const clearSelection = useCallback(() => setSelectedPolygonIds([]), []);

  const togglePolygon = useCallback((id: string, multiSelect = true) => {
    setSelectedPolygonIds((current) => {
      if (!multiSelect) return [id];
      return current.includes(id) ? current.filter((x) => x !== id) : [...current, id];
    });
  }, []);

  const hitTest = useCallback((args: {
    point: CanvasPoint;
    landmarks: FaceMeshPoint[];
    polygons: FaceMeshPolygon[];
    width: number;
    height: number;
  }) => {
    const { point, landmarks, polygons, width, height } = args;

    // Reverse order so visually top polygons win when regions overlap.
    for (const poly of [...polygons].reverse()) {
      const canvasPolygon = poly.indices.map((idx) => {
        const p = landmarks[idx];
        return { x: p.x * width, y: p.y * height };
      });
      if (pointInPolygon(point, canvasPolygon)) return poly;
    }
    return null;
  }, []);

  const selectedSummary = useMemo(() => selectedPolygonIds.join(", "), [selectedPolygonIds]);

  return {
    selectedPolygonIds,
    hoveredPolygonId,
    setHoveredPolygonId,
    selectedSummary,
    isSelected,
    togglePolygon,
    clearSelection,
    hitTest,
  };
}
