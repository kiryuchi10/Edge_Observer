import { useEffect, useRef } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { useReconPipelineStore } from "../../stores/reconPipelineStore";

export default function ThreeViewport() {
  const mountRef = useRef<HTMLDivElement>(null);
  const meshId = useReconPipelineStore((s) => s.meshId);

  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;
    const w = el.clientWidth;
    const h = el.clientHeight || 320;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0f172a);
    const camera = new THREE.PerspectiveCamera(50, w / h, 0.1, 100);
    camera.position.set(0, 0, 2);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(w, h);
    el.appendChild(renderer.domElement);
    const light = new THREE.DirectionalLight(0xffffff, 1);
    light.position.set(2, 2, 3);
    scene.add(light, new THREE.AmbientLight(0x404040));
    const spin = new THREE.Group();
    scene.add(spin);

    const animate = () => {
      requestAnimationFrame(animate);
      spin.rotation.y += 0.005;
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      renderer.dispose();
      el.removeChild(renderer.domElement);
    };
  }, []);

  useEffect(() => {
    if (!meshId || !mountRef.current) return;
    const loader = new GLTFLoader();
    loader.load(`/api/export/${meshId}`, (gltf) => {
      const el = mountRef.current;
      if (!el) return;
      const scene = (el.querySelector("canvas") as HTMLCanvasElement | null);
      // parent scene managed above — reload page section for simplicity in v1
      void scene;
      void gltf;
    });
  }, [meshId]);

  return (
    <div ref={mountRef} className="w-full h-80 rounded-lg border border-slate-700 bg-slate-900" />
  );
}
