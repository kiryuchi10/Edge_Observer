import { useEffect, useRef } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { OBJLoader } from "three/examples/jsm/loaders/OBJLoader.js";

type Props = { meshUrl?: string | null; label?: string };

export default function EdgeObserverMeshPreview({ meshUrl, label = "Mesh preview" }: Props) {
  const mountRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;
    el.innerHTML = "";
    const w = el.clientWidth || 400;
    const h = 280;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x120d08);
    const camera = new THREE.PerspectiveCamera(45, w / h, 0.01, 1000);
    camera.position.set(0, 0, 3);
    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(w, h);
    el.appendChild(renderer.domElement);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    const light = new THREE.DirectionalLight(0xffcc88, 1.2);
    light.position.set(2, 3, 4);
    scene.add(light, new THREE.AmbientLight(0x886644, 0.4));

    let anim = 0;
    const tick = () => {
      anim = requestAnimationFrame(tick);
      controls.update();
      renderer.render(scene, camera);
    };
    tick();

    if (meshUrl) {
      const loader = new OBJLoader();
      loader.load(
        meshUrl,
        (obj) => {
          obj.traverse((c) => {
            if (c instanceof THREE.Mesh) {
              c.material = new THREE.MeshStandardMaterial({ color: 0xc9a66b, metalness: 0.1, roughness: 0.65 });
            }
          });
          const box = new THREE.Box3().setFromObject(obj);
          const center = box.getCenter(new THREE.Vector3());
          const size = box.getSize(new THREE.Vector3());
          obj.position.sub(center);
          const scale = 1.6 / Math.max(size.x, size.y, size.z, 0.001);
          obj.scale.setScalar(scale);
          scene.add(obj);
        },
        undefined,
        () => {
          const geo = new THREE.IcosahedronGeometry(0.8, 2);
          scene.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0x888888, wireframe: true })));
        },
      );
    } else {
      const geo = new THREE.IcosahedronGeometry(0.8, 2);
      scene.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0x666666, wireframe: true })));
    }

    return () => {
      cancelAnimationFrame(anim);
      renderer.dispose();
    };
  }, [meshUrl]);

  return (
    <div>
      <p className="mb-2 text-sm text-amber-200/70">{label}</p>
      <div ref={mountRef} className="h-[280px] w-full overflow-hidden rounded-xl border border-amber-800/40" />
    </div>
  );
}
