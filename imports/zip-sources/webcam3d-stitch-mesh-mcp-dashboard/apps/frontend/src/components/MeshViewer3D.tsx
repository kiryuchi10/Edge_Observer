import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OBJLoader } from "three/examples/jsm/loaders/OBJLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { usePipelineStore } from "../store/pipelineStore";

export default function MeshViewer3D() {
  const containerRef = useRef<HTMLDivElement>(null);
  const { meshData } = usePipelineStore();
  const [wireframe, setWireframe] = useState(false);
  const [showGrid, setShowGrid] = useState(true);
  const [showAxes, setShowAxes] = useState(true);

  useEffect(() => {
    const container = containerRef.current;
    if (!container || !meshData.objUrl) return;

    container.innerHTML = "";

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x020617);

    const camera = new THREE.PerspectiveCamera(55, container.clientWidth / container.clientHeight, 0.01, 1000);
    camera.position.set(3, 2, 5);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(container.clientWidth, container.clientHeight);
    renderer.setPixelRatio(window.devicePixelRatio);
    container.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    scene.add(new THREE.AmbientLight(0xffffff, 0.6));
    const light = new THREE.DirectionalLight(0xffffff, 1.0);
    light.position.set(5, 5, 5);
    scene.add(light);

    const grid = new THREE.GridHelper(10, 10, 0x334155, 0x1e293b);
    grid.visible = showGrid;
    scene.add(grid);

    const axes = new THREE.AxesHelper(2);
    axes.visible = showAxes;
    scene.add(axes);

    const loader = new OBJLoader();
    loader.load(
      meshData.objUrl,
      (object) => {
        const box = new THREE.Box3().setFromObject(object);
        const center = box.getCenter(new THREE.Vector3());
        const size = box.getSize(new THREE.Vector3());
        object.position.sub(center);
        const maxDim = Math.max(size.x, size.y, size.z) || 1;
        object.scale.multiplyScalar(3 / maxDim);

        object.traverse((child) => {
          if (child instanceof THREE.Mesh) {
            child.material = new THREE.MeshStandardMaterial({
              color: 0x38bdf8,
              roughness: 0.55,
              metalness: 0.05,
              wireframe,
            });
          }
        });
        scene.add(object);
      },
      undefined,
      () => {
        const canvas = document.createElement("div");
        canvas.className = "p-4 text-red-300";
        canvas.textContent = "Failed to load OBJ. Try downloading and opening in Blender.";
        container.appendChild(canvas);
      }
    );

    function animate() {
      controls.update();
      renderer.render(scene, camera);
      requestAnimationFrame(animate);
    }
    animate();

    function resize() {
      camera.aspect = container.clientWidth / container.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(container.clientWidth, container.clientHeight);
    }
    window.addEventListener("resize", resize);

    return () => {
      window.removeEventListener("resize", resize);
      renderer.dispose();
      container.innerHTML = "";
    };
  }, [meshData.objUrl, wireframe, showGrid, showAxes]);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
      <div className="mb-3 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-white">3D Mesh Viewer</h2>
          <p className="text-xs text-slate-400">Drag to rotate, scroll to zoom.</p>
        </div>
        <div className="flex gap-2 text-xs">
          <button onClick={() => setWireframe((v) => !v)} className="rounded-lg bg-slate-800 px-2 py-1 text-slate-200">Wire</button>
          <button onClick={() => setShowGrid((v) => !v)} className="rounded-lg bg-slate-800 px-2 py-1 text-slate-200">Grid</button>
          <button onClick={() => setShowAxes((v) => !v)} className="rounded-lg bg-slate-800 px-2 py-1 text-slate-200">Axes</button>
        </div>
      </div>
      {!meshData.objUrl ? (
        <div className="flex h-[420px] items-center justify-center rounded-xl bg-slate-950 text-center text-slate-500">
          <div>
            <div className="text-5xl">📦</div>
            <p className="mt-3">Generate or upload an OBJ mesh to preview it here.</p>
          </div>
        </div>
      ) : (
        <div ref={containerRef} className="h-[420px] overflow-hidden rounded-xl bg-slate-950" />
      )}
    </div>
  );
}
