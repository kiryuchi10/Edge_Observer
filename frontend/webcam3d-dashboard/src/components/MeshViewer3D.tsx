import { useEffect, useRef } from "react";
import * as THREE from "three";
import { OBJLoader } from "three/examples/jsm/loaders/OBJLoader.js";
import { STLLoader } from "three/examples/jsm/loaders/STLLoader.js";
import { usePipelineStore } from "../store/pipelineStore";

export default function MeshViewer3D() {
  const ref = useRef<HTMLDivElement>(null);
  const { meshUrl } = usePipelineStore();
  useEffect(() => {
    if (!ref.current || !meshUrl) return;
    const el = ref.current; el.innerHTML = "";
    const scene = new THREE.Scene(); scene.background = new THREE.Color(0x020617);
    const camera = new THREE.PerspectiveCamera(60, el.clientWidth / el.clientHeight, 0.01, 1000); camera.position.set(0, 0, 5);
    const renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setSize(el.clientWidth, el.clientHeight); el.appendChild(renderer.domElement);
    scene.add(new THREE.AmbientLight(0xffffff, 0.8));
    const light = new THREE.DirectionalLight(0xffffff, 1); light.position.set(3, 4, 5); scene.add(light);
    const grid = new THREE.GridHelper(6, 12, 0x334155, 0x1e293b); scene.add(grid);
    const material = new THREE.MeshStandardMaterial({ color: 0x3b82f6, roughness: 0.45, metalness: 0.05 });
    function fit(obj: THREE.Object3D) { const box = new THREE.Box3().setFromObject(obj); const center = box.getCenter(new THREE.Vector3()); const size = box.getSize(new THREE.Vector3()); obj.position.sub(center); const s = 3 / Math.max(size.x || 1, size.y || 1, size.z || 1); obj.scale.multiplyScalar(s); scene.add(obj); }
    if (meshUrl.toLowerCase().endsWith(".stl")) new STLLoader().load(meshUrl, (geo) => fit(new THREE.Mesh(geo, material)));
    else new OBJLoader().load(meshUrl, (obj) => { obj.traverse((c) => { if ((c as any).isMesh) (c as any).material = material; }); fit(obj); });
    let down = false, px = 0, py = 0;
    const rotateTargets = () => scene.children.filter(c => !(c as any).isLight && c.type !== "GridHelper");
    renderer.domElement.onmousedown = e => { down = true; px = e.clientX; py = e.clientY; };
    window.onmouseup = () => { down = false; };
    renderer.domElement.onmousemove = e => { if (!down) return; const dx=e.clientX-px, dy=e.clientY-py; rotateTargets().forEach(o => { o.rotation.y += dx*0.01; o.rotation.x += dy*0.01; }); px=e.clientX; py=e.clientY; };
    renderer.domElement.onwheel = e => { e.preventDefault(); camera.position.z = Math.max(1, Math.min(20, camera.position.z + e.deltaY*0.01)); };
    let id=0; const anim=()=>{ id=requestAnimationFrame(anim); renderer.render(scene,camera); }; anim();
    return () => { cancelAnimationFrame(id); renderer.dispose(); el.innerHTML = ""; };
  }, [meshUrl]);
  return <section className="relative h-[520px] overflow-hidden rounded-2xl border border-slate-800 bg-slate-950" ref={ref}>{!meshUrl && <div className="flex h-full items-center justify-center text-center text-slate-400"><div><div className="mb-3 text-6xl">📦</div><p>Upload/reconstruct or run MCP command to preview mesh.</p><p className="text-xs text-slate-600">Drag = rotate, wheel = zoom</p></div></div>}</section>;
}
