import { useCallback, useState } from "react";
import type { FaceMeshPoint } from "../config/faceMeshConfig";

export type MeshTransform = {
  offsetX: number;
  offsetY: number;
  scale: number;
  rotation: number;
};

const IDENTITY: MeshTransform = { offsetX: 0, offsetY: 0, scale: 1, rotation: 0 };

export function applyTransform(points: FaceMeshPoint[], t: MeshTransform): FaceMeshPoint[] {
  const cx = 0.5;
  const cy = 0.5;
  const rad = (t.rotation * Math.PI) / 180;
  const cos = Math.cos(rad);
  const sin = Math.sin(rad);
  return points.map((p) => {
    let x = (p.x - cx) * t.scale;
    let y = (p.y - cy) * t.scale;
    const rx = x * cos - y * sin;
    const ry = x * sin + y * cos;
    return {
      id: p.id,
      x: Math.min(1, Math.max(0, rx + cx + t.offsetX)),
      y: Math.min(1, Math.max(0, ry + cy + t.offsetY)),
    };
  });
}

export function useMeshTransform(initial: MeshTransform = IDENTITY) {
  const [transform, setTransform] = useState<MeshTransform>(initial);
  const [dragging, setDragging] = useState(false);
  const [lastPointer, setLastPointer] = useState<{ x: number; y: number } | null>(null);

  const reset = useCallback(() => setTransform(IDENTITY), []);

  const startDrag = useCallback((normX: number, normY: number) => {
    setDragging(true);
    setLastPointer({ x: normX, y: normY });
  }, []);

  const moveDrag = useCallback(
    (normX: number, normY: number) => {
      if (!dragging || !lastPointer) return;
      setTransform((t) => ({
        ...t,
        offsetX: t.offsetX + (normX - lastPointer.x),
        offsetY: t.offsetY + (normY - lastPointer.y),
      }));
      setLastPointer({ x: normX, y: normY });
    },
    [dragging, lastPointer],
  );

  const endDrag = useCallback(() => {
    setDragging(false);
    setLastPointer(null);
  }, []);

  const nudge = useCallback((dx: number, dy: number, dScale = 0, dRot = 0) => {
    setTransform((t) => ({
      offsetX: t.offsetX + dx,
      offsetY: t.offsetY + dy,
      scale: Math.min(1.8, Math.max(0.5, t.scale + dScale)),
      rotation: t.rotation + dRot,
    }));
  }, []);

  const patch = useCallback((partial: Partial<MeshTransform>) => {
    setTransform((t) => ({ ...t, ...partial }));
  }, []);

  return {
    transform,
    setTransform,
    patch,
    reset,
    dragging,
    startDrag,
    moveDrag,
    endDrag,
    nudge,
    apply: (points: FaceMeshPoint[]) => applyTransform(points, transform),
  };
}
