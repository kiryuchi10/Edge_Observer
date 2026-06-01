import { useCallback, useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { useReconPipelineStore } from "../../stores/reconPipelineStore";

interface MeshEntry {
  id: string;
  verts: number;
  faces: number;
  object: THREE.Group;
}

export default function MeshViewport() {
  const mountRef = useRef<HTMLDivElement>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const sceneRef = useRef<THREE.Scene | null>(null);
  const cameraRef = useRef<THREE.PerspectiveCamera | null>(null);
  const controlsRef = useRef<OrbitControls | null>(null);
  const frameRef = useRef(0);
  const meshesRef = useRef<MeshEntry[]>([]);
  const loaderRef = useRef(new GLTFLoader());

  const [wireframe, setWireframe] = useState(false);
  const [status, setStatus] = useState("Awaiting mesh…");
  const { meshes, pushLog } = useReconPipelineStore();

  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;
    const W = mount.clientWidth;
    const H = mount.clientHeight || 280;

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(W, H);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    mount.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#0a0a14");
    sceneRef.current = scene;

    const camera = new THREE.PerspectiveCamera(55, W / H, 0.01, 100);
    camera.position.set(0, 1.5, 3);
    cameraRef.current = camera;

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controlsRef.current = controls;

    scene.add(new THREE.AmbientLight(0xffffff, 0.5));
    const key = new THREE.DirectionalLight(0xffffff, 1);
    key.position.set(3, 5, 4);
    scene.add(key);
    scene.add(new THREE.GridHelper(10, 20, 0x222233, 0x111122));

    const animate = () => {
      frameRef.current = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    const ro = new ResizeObserver(() => {
      const w = mount.clientWidth;
      const h = mount.clientHeight || 280;
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    });
    ro.observe(mount);

    return () => {
      cancelAnimationFrame(frameRef.current);
      ro.disconnect();
      renderer.dispose();
      mount.removeChild(renderer.domElement);
    };
  }, []);

  const loadGLB = useCallback(
    (meshId: string): Promise<THREE.Group | null> =>
      new Promise((resolve) => {
        loaderRef.current.load(
          `/api/export/${meshId}`,
          (gltf) => {
            const group = gltf.scene;
            const box = new THREE.Box3().setFromObject(group);
            const center = box.getCenter(new THREE.Vector3());
            const size = box.getSize(new THREE.Vector3());
            const maxDim = Math.max(size.x, size.y, size.z);
            const scale = maxDim > 0 ? 2 / maxDim : 1;
            group.position.sub(center);
            group.scale.setScalar(scale);
            group.traverse((child) => {
              if ((child as THREE.Mesh).isMesh) {
                const mesh = child as THREE.Mesh;
                mesh.material = new THREE.MeshStandardMaterial({
                  color: 0x8899cc,
                  roughness: 0.6,
                  metalness: 0.1,
                  wireframe,
                  side: THREE.DoubleSide,
                });
              }
            });
            group.name = `mesh_${meshId}`;
            resolve(group);
          },
          undefined,
          () => resolve(null),
        );
      }),
    [wireframe],
  );

  useEffect(() => {
    const latest = meshes[0];
    if (!latest || meshesRef.current.some((m) => m.id === latest.id)) return;

    (async () => {
      setStatus("Loading GLB…");
      const object = await loadGLB(latest.id);
      if (!object || !sceneRef.current) {
        setStatus("Load failed");
        return;
      }
      sceneRef.current.add(object);
      meshesRef.current.forEach(({ object: o }) => { o.visible = false; });
      object.visible = true;
      meshesRef.current = [{ id: latest.id, verts: latest.verts, faces: latest.faces, object }, ...meshesRef.current].slice(0, 5);
      setStatus(`${latest.verts.toLocaleString()} v · ${latest.faces.toLocaleString()} f`);
      pushLog({ time: new Date().toLocaleTimeString(), level: "INFO", message: `Viewport loaded ${latest.id}` });
    })();
  }, [meshes, loadGLB, pushLog]);

  return (
    <div className="flex flex-col h-full bg-[#030712] border-l border-[#1f2937]">
      <div className="flex items-center gap-2 px-2 py-1 border-b border-[#1f2937] text-[10px]">
        <span className="text-[#6b7280]">3D Viewport</span>
        <button type="button" className="px-2 py-0.5 rounded border border-[#374151] text-gray-400" onClick={() => setWireframe(!wireframe)}>
          {wireframe ? "Solid" : "Wire"}
        </button>
        <span className="flex-1 text-right text-[#4b5563]">{status}</span>
      </div>
      <div ref={mountRef} className="flex-1 min-h-[240px]" />
    </div>
  );
}
