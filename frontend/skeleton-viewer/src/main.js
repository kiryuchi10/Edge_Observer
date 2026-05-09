import * as THREE from "three";

const video = document.getElementById("cam");
const statusEl = document.getElementById("cam-status");
const canvas = document.getElementById("c3d");

async function initWebcam() {
  statusEl.textContent = "카메라 권한 요청 중…";
  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: "environment" },
      audio: false,
    });
    video.srcObject = stream;
    statusEl.textContent = "웹캠 활성화 (관측 영역 표시는 향후 CV 파이프라인 연동)";
  } catch (e) {
    statusEl.textContent = `웹캠 불가: ${e.message}`;
  }
}

function buildScene(spec) {
  const w = canvas.clientWidth || 640;
  const h = canvas.clientHeight || 420;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setSize(w, h, false);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x08090c);

  const camera = new THREE.PerspectiveCamera(50, w / h, 0.01, 20);
  camera.position.set(0.45, 0.35, 0.95);
  camera.lookAt(0, 0, -0.35);

  scene.add(new THREE.AmbientLight(0x606068, 0.9));
  const dir = new THREE.DirectionalLight(0xffffff, 0.5);
  dir.position.set(1, 2, 1);
  scene.add(dir);

  const cx = spec.bbox_center[0],
    cy = spec.bbox_center[1],
    cz = spec.bbox_center[2];
  const sx = spec.bbox_size[0],
    sy = spec.bbox_size[1],
    sz = spec.bbox_size[2];

  const boxGeo = new THREE.BoxGeometry(sx * 2, sy * 2, sz * 2);
  const edges = new THREE.EdgesGeometry(boxGeo);
  const wire = new THREE.LineSegments(
    edges,
    new THREE.LineBasicMaterial({ color: 0x4fc3f7 }),
  );
  wire.position.set(cx, cy, cz);
  scene.add(wire);

  const jointMat = new THREE.MeshStandardMaterial({ color: 0xffb74d, metalness: 0.2, roughness: 0.5 });
  for (const j of spec.joints || []) {
    const s = new THREE.Mesh(new THREE.SphereGeometry(0.018, 16, 16), jointMat);
    s.position.set(j.x, j.y, j.z);
    scene.add(s);
  }

  const grid = new THREE.GridHelper(2, 16, 0x2a2f3a, 0x1a1d24);
  grid.position.y = -0.55;
  scene.add(grid);

  return { scene, camera, renderer };
}

async function loadSpec() {
  const url = "/api/v1/demo/skeleton-demo";
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

let ctx = null;

async function main() {
  await initWebcam();
  let spec;
  try {
    spec = await loadSpec();
  } catch (e) {
    statusEl.textContent += ` | API 실패: ${e.message} — 기본 박스 사용`;
    spec = {
      bbox_size: [0.35, 0.5, 0.12],
      bbox_center: [0, 0.08, -0.4],
      joints: [
        { id: "root", x: 0, y: 0, z: -0.4 },
        { id: "top_left", x: -0.12, y: 0.25, z: -0.38 },
      ],
    };
  }
  ctx = buildScene(spec);

  function frame() {
    requestAnimationFrame(frame);
    if (ctx) {
      const t = performance.now() * 0.0004;
      ctx.scene.rotation.y = t * 0.15;
      ctx.renderer.render(ctx.scene, ctx.camera);
    }
  }
  frame();

  window.addEventListener("resize", () => {
    if (!ctx) return;
    const w = canvas.clientWidth;
    const h = canvas.clientHeight;
    ctx.camera.aspect = w / h;
    ctx.camera.updateProjectionMatrix();
    ctx.renderer.setSize(w, h, false);
  });
}

main();
