import * as THREE from "three";

export type SegmentInfo = {
  id: string;
  label: string;
  vertexCount: number;
  triangleCount: number;
  mesh: THREE.Mesh;
};

const PALETTE = [
  0xf59e0b, 0xfb923c, 0xfbbf24, 0x34d399, 0x60a5fa, 0xa78bfa, 0xf472b6, 0x22d3ee,
];

function materialForIndex(i: number, selected: boolean, dimmed: boolean): THREE.MeshStandardMaterial {
  const color = PALETTE[i % PALETTE.length];
  return new THREE.MeshStandardMaterial({
    color,
    roughness: 0.42,
    metalness: 0.08,
    transparent: dimmed,
    opacity: dimmed ? 0.12 : 1,
    emissive: selected ? new THREE.Color(color).multiplyScalar(0.35) : new THREE.Color(0x000000),
  });
}

function buildFaceAdjacency(geometry: THREE.BufferGeometry): Map<number, Set<number>> {
  const index = geometry.index;
  const pos = geometry.attributes.position;
  const faceCount = index ? index.count / 3 : pos.count / 3;
  const neighbors = new Map<number, Set<number>>();
  const edgeToFaces = new Map<string, number[]>();

  const vtx = (face: number, corner: number) => (index ? index.getX(face * 3 + corner) : face * 3 + corner);
  const edgeKey = (a: number, b: number) => (a < b ? `${a}_${b}` : `${b}_${a}`);

  for (let f = 0; f < faceCount; f++) {
    neighbors.set(f, new Set());
    for (let c = 0; c < 3; c++) {
      const a = vtx(f, c);
      const b = vtx(f, (c + 1) % 3);
      const key = edgeKey(a, b);
      const list = edgeToFaces.get(key) ?? [];
      list.push(f);
      edgeToFaces.set(key, list);
    }
  }
  for (const faces of edgeToFaces.values()) {
    if (faces.length === 2) {
      neighbors.get(faces[0])!.add(faces[1]);
      neighbors.get(faces[1])!.add(faces[0]);
    }
  }
  return neighbors;
}

function faceComponents(faceCount: number, neighbors: Map<number, Set<number>>): number[][] {
  const seen = new Uint8Array(faceCount);
  const out: number[][] = [];
  for (let s = 0; s < faceCount; s++) {
    if (seen[s]) continue;
    const comp: number[] = [];
    const stack = [s];
    seen[s] = 1;
    while (stack.length) {
      const f = stack.pop()!;
      comp.push(f);
      for (const nb of neighbors.get(f) ?? []) {
        if (!seen[nb]) {
          seen[nb] = 1;
          stack.push(nb);
        }
      }
    }
    out.push(comp);
  }
  return out;
}

/** Split single geometry into connected triangle components (smallest parts first). */
export function splitGeometryComponents(geometry: THREE.BufferGeometry): THREE.BufferGeometry[] {
  const index = geometry.index;
  const pos = geometry.attributes.position;
  const faceCount = index ? index.count / 3 : pos.count / 3;
  if (faceCount === 0) return [];

  const neighbors = buildFaceAdjacency(geometry);
  const components = faceComponents(faceCount, neighbors).sort((a, b) => a.length - b.length);

  return components.map((faces) => {
    const g = new THREE.BufferGeometry();
    const vertices: number[] = [];
    const remap = new Map<number, number>();

    const pushVertex = (vi: number) => {
      if (!remap.has(vi)) {
        remap.set(vi, remap.size);
        vertices.push(pos.getX(vi), pos.getY(vi), pos.getZ(vi));
      }
      return remap.get(vi)!;
    };

    const idx: number[] = [];
    for (const f of faces) {
      for (let c = 0; c < 3; c++) {
        const vi = index ? index.getX(f * 3 + c) : f * 3 + c;
        idx.push(pushVertex(vi));
      }
    }
    g.setAttribute("position", new THREE.Float32BufferAttribute(vertices, 3));
    g.setIndex(idx);
    g.computeVertexNormals();
    return g;
  });
}

/** OBJ group or STL connected components → selectable segments. */
export function objectToSegments(root: THREE.Object3D): SegmentInfo[] {
  const meshes: THREE.Mesh[] = [];
  root.traverse((c) => {
    if ((c as THREE.Mesh).isMesh) meshes.push(c as THREE.Mesh);
  });

  const segments: SegmentInfo[] = [];
  let idx = 0;

  if (meshes.length > 1) {
    meshes.forEach((m, i) => {
      const geo = m.geometry.clone();
      const tri = geo.index ? geo.index.count / 3 : (geo.attributes.position?.count ?? 0) / 3;
      const mesh = new THREE.Mesh(geo, materialForIndex(idx, false, false));
      segments.push({
        id: `part-${i}`,
        label: `Part ${i + 1}`,
        vertexCount: geo.attributes.position?.count ?? 0,
        triangleCount: tri,
        mesh,
      });
      idx++;
    });
    return segments.sort((a, b) => a.triangleCount - b.triangleCount);
  }

  const geo = meshes[0]?.geometry;
  if (!geo) return [];

  const parts = splitGeometryComponents(geo);
  parts.forEach((g, i) => {
    const tri = g.index ? g.index.count / 3 : (g.attributes.position?.count ?? 0) / 3;
    segments.push({
      id: `seg-${i}`,
      label: `Segment ${i + 1}`,
      vertexCount: g.attributes.position?.count ?? 0,
      triangleCount: tri,
      mesh: new THREE.Mesh(g, materialForIndex(idx, false, false)),
    });
    idx++;
  });
  return segments.sort((a, b) => a.triangleCount - b.triangleCount);
}

export function fitGroupToView(group: THREE.Group, camera: THREE.PerspectiveCamera, margin = 1.35) {
  const box = new THREE.Box3().setFromObject(group);
  const size = box.getSize(new THREE.Vector3());
  const center = box.getCenter(new THREE.Vector3());
  group.position.sub(center);
  const maxDim = Math.max(size.x, size.y, size.z, 1e-6);
  const scale = (3 * margin) / maxDim;
  group.scale.setScalar(scale);
  camera.position.set(0, 0, 5);
  camera.lookAt(0, 0, 0);
}

export function segmentPaletteColor(index: number): string {
  return `#${PALETTE[index % PALETTE.length].toString(16).padStart(6, "0")}`;
}
