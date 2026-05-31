import { useCallback, useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OBJLoader } from "three/examples/jsm/loaders/OBJLoader.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { usePipelineStore } from "../store/pipelineStore";
import OpenInBlenderButton from "./OpenInBlenderButton";
import {
  createTextSprite,
  fitGroupToView,
  objectToSegments,
  segmentCentroid,
  segmentPaletteColor,
  type SegmentInfo,
} from "../lib/meshSegments";

const CATEGORY_BADGE: Record<string, string> = {
  eye: "👁 눈",
  nose: "👃 코",
  mouth: "👄 입",
  forehead: "이마",
  cheek: "볼",
  jaw: "턱",
};

export default function MeshViewer3D() {
  const mountRef = useRef<HTMLDivElement>(null);
  const { meshUrl, projectId, videoId, faceMeshRegionLabels } = usePipelineStore();
  const [segments, setSegments] = useState<SegmentInfo[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const selectionRef = useRef<string | null>(null);
  const sceneRef = useRef<{
    segments: SegmentInfo[];
    group: THREE.Group;
    camera: THREE.PerspectiveCamera;
    controls: OrbitControls;
    renderer: THREE.WebGLRenderer;
    raycaster: THREE.Raycaster;
    pointer: THREE.Vector2;
  } | null>(null);

  const applySelection = useCallback((id: string | null, segList: SegmentInfo[]) => {
    selectionRef.current = id;
    setSelectedId(id);
    segList.forEach((s, i) => {
      const selected = s.id === id;
      const dimmed = id !== null && !selected;
      const mat = s.mesh.material as THREE.MeshStandardMaterial;
      mat.transparent = dimmed;
      mat.opacity = dimmed ? 0.15 : 1;
      mat.emissive.set(selected ? parseInt(segmentPaletteColor(i).slice(1), 16) : 0);
      s.mesh.visible = true;
    });
    const ctx = sceneRef.current;
    if (!ctx || !id) return;
    const target = segList.find((s) => s.id === id);
    if (!target) return;
    const box = new THREE.Box3().setFromObject(target.mesh);
    const center = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());
    const dist = Math.max(size.x, size.y, size.z) * 2.2;
    ctx.controls.target.copy(center);
    ctx.camera.position.set(center.x, center.y, center.z + Math.max(dist, 2));
    ctx.controls.update();
  }, []);

  useEffect(() => {
    if (!mountRef.current || !meshUrl) {
      setSegments([]);
      setSelectedId(null);
      return;
    }

    const el = mountRef.current;
    el.innerHTML = "";
    setLoading(true);
    setError(null);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x1b130c);
    const camera = new THREE.PerspectiveCamera(55, el.clientWidth / Math.max(el.clientHeight, 1), 0.01, 1000);
    camera.position.set(0, 0, 5);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(window.devicePixelRatio);
    renderer.setSize(el.clientWidth, el.clientHeight);
    el.appendChild(renderer.domElement);

    scene.add(new THREE.AmbientLight(0xffffff, 0.75));
    const dir = new THREE.DirectionalLight(0xfff7ed, 1.1);
    dir.position.set(4, 6, 5);
    scene.add(dir);
    const grid = new THREE.GridHelper(6, 12, 0x92400e, 0x451a03);
    scene.add(grid);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.rotateSpeed = 0.65;
    controls.zoomSpeed = 1.1;

    const group = new THREE.Group();
    scene.add(group);
    const labelGroup = new THREE.Group();
    scene.add(labelGroup);

    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let segList: SegmentInfo[] = [];
    let labelSprites: THREE.Sprite[] = [];
    let disposed = false;

    const onLoaded = (root: THREE.Object3D) => {
      if (disposed) return;
      segList = objectToSegments(root, faceMeshRegionLabels);
      segList.forEach((s) => group.add(s.mesh));
      fitGroupToView(group, camera);

      labelSprites.forEach((sp) => {
        sp.material.map?.dispose();
        sp.material.dispose();
      });
      labelGroup.clear();
      labelSprites = segList.map((s) => {
        const badge = s.category ? CATEGORY_BADGE[s.category] || s.label : s.label;
        const short = badge.length > 18 ? badge.slice(0, 16) + "…" : badge;
        const sprite = createTextSprite(short);
        const c = segmentCentroid(s.mesh);
        sprite.position.copy(c);
        sprite.position.z += 0.08;
        labelGroup.add(sprite);
        return sprite;
      });

      setSegments(segList);
      setSelectedId(null);
      setLoading(false);
      sceneRef.current = { segments: segList, group, camera, controls, renderer, raycaster, pointer };
    };

    const onFail = (msg: string) => {
      if (disposed) return;
      setError(msg);
      setLoading(false);
    };

    if (meshUrl.toLowerCase().endsWith(".stl")) {
      new STLLoader().load(
        meshUrl,
        (geo) => {
          const root = new THREE.Mesh(geo);
          onLoaded(root);
        },
        undefined,
        () => onFail("Failed to load STL mesh")
      );
    } else {
      new OBJLoader().load(
        meshUrl,
        (obj) => onLoaded(obj),
        undefined,
        () => onFail("Failed to load OBJ mesh")
      );
    }

    const pick = (clientX: number, clientY: number) => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const meshes = segList.map((s) => s.mesh);
      const hits = raycaster.intersectObjects(meshes, false);
      if (hits.length > 0) {
        const hitMesh = hits[0].object as THREE.Mesh;
        const seg = segList.find((s) => s.mesh === hitMesh);
        if (seg) {
          const next = selectionRef.current === seg.id ? null : seg.id;
          applySelection(next, segList);
        }
      }
    };

    renderer.domElement.addEventListener("click", (e) => pick(e.clientX, e.clientY));

    let frameId = 0;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    const onResize = () => {
      if (!el) return;
      camera.aspect = el.clientWidth / Math.max(el.clientHeight, 1);
      camera.updateProjectionMatrix();
      renderer.setSize(el.clientWidth, el.clientHeight);
    };
    window.addEventListener("resize", onResize);

    return () => {
      disposed = true;
      cancelAnimationFrame(frameId);
      window.removeEventListener("resize", onResize);
      labelSprites.forEach((sp) => {
        sp.material.map?.dispose();
        sp.material.dispose();
      });
      controls.dispose();
      renderer.dispose();
      sceneRef.current = null;
      el.innerHTML = "";
    };
  }, [meshUrl, faceMeshRegionLabels, applySelection]);

  return (
    <section className="grid grid-cols-1 gap-3 lg:grid-cols-[1fr_220px]">
      <div
        className="relative h-[520px] overflow-hidden rounded-2xl border border-amber-800/40 bg-[#120d08]"
        ref={mountRef}
      >
        {!meshUrl && (
          <div className="flex h-full items-center justify-center text-center text-amber-200/70">
            <div>
              <div className="mb-3 text-5xl">📦</div>
              <p className="font-medium text-amber-100">Upload / reconstruct / MCP command → preview mesh</p>
              <p className="mt-2 text-xs text-amber-300/70">Drag = rotate · Wheel = zoom · Click part = ROI focus</p>
            </div>
          </div>
        )}
        {loading && meshUrl && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/40 text-sm text-amber-200">
            Splitting mesh into segments…
          </div>
        )}
        {error && (
          <div className="absolute bottom-3 left-3 right-3 rounded-lg bg-red-950/90 px-3 py-2 text-xs text-red-200">
            {error}
          </div>
        )}
      </div>

      <aside className="rounded-2xl border border-amber-800/40 bg-[#24170f] p-3">
        <div className="mb-2 flex flex-col gap-2">
          <OpenInBlenderButton meshUrl={meshUrl} projectId={projectId} videoId={videoId} />
        </div>
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-sm font-bold text-amber-100">Mesh parts</h3>
          {selectedId && (
            <button
              type="button"
              className="text-xs text-orange-300 hover:underline"
              onClick={() => applySelection(null, segments)}
            >
              Show all
            </button>
          )}
        </div>
        <p className="mb-2 text-[10px] leading-snug text-amber-200/55">
          Face mesh regions show labels (눈·코·입). Click a row or mesh to focus ROI.
        </p>
        <ul className="max-h-[460px] space-y-1 overflow-y-auto">
          {segments.length === 0 && (
            <li className="text-xs text-amber-200/50">No segments yet</li>
          )}
          {segments.map((s, i) => (
            <li key={s.id}>
              <button
                type="button"
                onClick={() => applySelection(selectedId === s.id ? null : s.id, segments)}
                className={`flex w-full items-center gap-2 rounded-lg border px-2 py-2 text-left text-xs transition ${
                  selectedId === s.id
                    ? "border-orange-400 bg-orange-500/20 text-amber-50"
                    : "border-amber-800/30 bg-[#1a120b] text-amber-100/85 hover:border-amber-600/50"
                }`}
              >
                <span
                  className="h-3 w-3 shrink-0 rounded-full"
                  style={{ backgroundColor: segmentPaletteColor(i) }}
                />
                <span className="flex-1">
                  <span className="block font-medium">
                    {s.category && CATEGORY_BADGE[s.category] ? (
                      <span>{CATEGORY_BADGE[s.category]} · {s.label}</span>
                    ) : (
                      s.label
                    )}
                  </span>
                  <span className="text-[10px] text-amber-200/50">
                    △ {s.triangleCount.toLocaleString()} · vtx {s.vertexCount.toLocaleString()}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </aside>
    </section>
  );
}
