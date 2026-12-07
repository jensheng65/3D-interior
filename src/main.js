import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { createExplorerAvatar } from "./avatar.js";
import { findRoomAt, resolvePositionXZ } from "./navigation.js";

const EYE_HEIGHT = 1.62;
const CHAR_RADIUS = 0.2;
const WALK_SPEED = 2.65;
const SPRINT_SPEED = 4.2;

const container = document.getElementById("canvas-container");
const loadingOverlay = document.getElementById("loading-overlay");
const loadingDetail = document.getElementById("loading-detail");
const fpsCrosshair = document.getElementById("fps-crosshair");
const roomBadge = document.getElementById("current-room-badge");
const roomLabelsLayer = document.getElementById("room-labels-layer");
const hintBar = document.getElementById("controls-hint-bar");
const touchDpad = document.getElementById("touch-dpad");

const btnFps = document.getElementById("mode-btn-fps");
const btnWow = document.getElementById("mode-btn-wow");
const btnTop = document.getElementById("mode-btn-top");
const btnPointerLock = document.getElementById("btn-pointer-lock");
const btnToggleLabels = document.getElementById("btn-toggle-labels");
const btnResetPos = document.getElementById("btn-reset-pos");

// --- Three.js Scene & Renderer ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xebe7df);

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
container.appendChild(renderer.domElement);

const camera = new THREE.PerspectiveCamera(62, window.innerWidth / window.innerHeight, 0.06, 120);

// --- Architectural Lighting (Optimized for smooth 60fps across GPU & cloud preview) ---
const hemiLight = new THREE.HemisphereLight(0xfafcff, 0xdccfbe, 1.45);
hemiLight.position.set(0, 15, 0);
scene.add(hemiLight);

const ambientLight = new THREE.AmbientLight(0xfff6ea, 0.35);
scene.add(ambientLight);

const sunLight = new THREE.DirectionalLight(0xfff5e4, 1.25);
sunLight.position.set(8.5, 16.5, 5.5);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(1024, 1024);
sunLight.shadow.camera.near = 1;
sunLight.shadow.camera.far = 38;
sunLight.shadow.camera.left = -9;
sunLight.shadow.camera.right = 10;
sunLight.shadow.camera.top = 12;
sunLight.shadow.camera.bottom = -12;
sunLight.shadow.bias = -0.0006;
scene.add(sunLight);
scene.add(sunLight.target);
sunLight.target.position.set(1.1, 0, -4.7);

// Warm indoor fill light that gently accompanies the explorer inside rooms + central living room light
const explorerRoomLight = new THREE.PointLight(0xfff1dc, 1.15, 8.5, 1.2);
explorerRoomLight.position.set(1.44, 2.38, -1.26);
scene.add(explorerRoomLight);

const centralWarmLight = new THREE.PointLight(0xfff2df, 0.85, 14.0, 1.1);
centralWarmLight.position.set(2.2, 2.45, -4.5);
scene.add(centralWarmLight);

// Subtle exterior ground plane so windows/balcony look grounded
const groundGeo = new THREE.PlaneGeometry(80, 80);
groundGeo.rotateX(-Math.PI / 2);
const groundMat = new THREE.MeshStandardMaterial({ color: 0xe2ddd3, roughness: 0.95 });
const exteriorGround = new THREE.Mesh(groundGeo, groundMat);
exteriorGround.position.y = -0.17;
exteriorGround.receiveShadow = true;
scene.add(exteriorGround);

// --- Explorer Avatar ---
const avatar = createExplorerAvatar();
scene.add(avatar.group);

// --- Application State ---
let navData = null;
const ceilingObjects = [];
const lintelObjects = [];
const cameraBlockers = [];
const roomLabelEls = [];
const indoorCeilingExtras = new THREE.Group();
indoorCeilingExtras.name = "IndoorCeilingArchitecturalDetails";
scene.add(indoorCeilingExtras);

let currentMode = "fps"; // 'fps' | 'wow' | 'top'
let showPlanLabels = true;

// Character world position & orientation (yaw=0 faces -Z, i.e., up the floorplan toward Dining/Master)
const charPos = { x: 1.44, z: -1.26 };
let charYaw = 0;

// Camera orientation
let camYaw = 0;
let fpsPitch = 0;
let wowPitch = 0.2;
let wowDist = 2.25;
let wowSmoothedDist = 2.25;
let topZoomFactor = 1.0;

// Smooth camera transition state when switching modes
const transition = {
  active: false,
  elapsed: 0,
  duration: 0.52,
  fromPos: new THREE.Vector3(),
  fromQuat: new THREE.Quaternion(),
  fromFov: 62,
};

// Input state
const keys = new Set();
const dpadState = { forward: false, backward: false, left: false, right: false };
let isLeftDragging = false;
let isRightDragging = false;
let lastPointerX = 0;
let lastPointerY = 0;
let headBobPhase = 0;

const raycaster = new THREE.Raycaster();
const tmpVecA = new THREE.Vector3();
const tmpVecB = new THREE.Vector3();
const tmpQuat = new THREE.Quaternion();
const tmpEuler = new THREE.Euler(0, 0, 0, "YXZ");

// --- Helper: Shortest Angle Interpolation ---
function lerpAngle(a, b, t) {
  let diff = ((b - a + Math.PI) % (Math.PI * 2)) - Math.PI;
  if (diff < -Math.PI) diff += Math.PI * 2;
  return a + diff * t;
}

function computeBaseTopHeight() {
  if (!navData) return 15.5;
  const b = navData.bounds;
  const spanX = (b.maxX - b.minX) + 1.8;
  const spanZ = (b.maxZ - b.minZ) + 2.2;
  const vFovRad = THREE.MathUtils.degToRad(46);
  const aspect = window.innerWidth / Math.max(1, window.innerHeight);
  const hForZ = (spanZ * 0.5) / Math.tan(vFovRad * 0.5);
  const hForX = (spanX * 0.5) / (Math.tan(vFovRad * 0.5) * aspect);
  return Math.max(hForZ, hForX);
}

// --- Mode Switching ---
function updateHintBar() {
  if (currentMode === "fps") {
    const locked = document.pointerLockElement === renderer.domElement;
    hintBar.innerHTML = `
      <span class="hint-item"><kbd class="kbd">W</kbd><kbd class="kbd">A</kbd><kbd class="kbd">S</kbd><kbd class="kbd">D</kbd> 室內走動</span>
      <span class="hint-item"><kbd class="kbd">Shift</kbd> 快走</span>
      <span class="hint-item"><kbd class="kbd">${locked ? "滑鼠移動" : "左鍵拖曳 / 點擊鎖定"}</kbd> 環顧四周</span>
      <span class="hint-item"><kbd class="kbd">1</kbd><kbd class="kbd">2</kbd><kbd class="kbd">3</kbd> 切換視角</span>
    `;
  } else if (currentMode === "wow") {
    hintBar.innerHTML = `
      <span class="hint-item"><kbd class="kbd">W</kbd><kbd class="kbd">A</kbd><kbd class="kbd">S</kbd><kbd class="kbd">D</kbd> 操控人物走動</span>
      <span class="hint-item"><kbd class="kbd">左鍵拖曳</kbd> 環繞觀察人物</span>
      <span class="hint-item"><kbd class="kbd">右鍵拖曳</kbd> 轉向並跟隨</span>
      <span class="hint-item"><kbd class="kbd">滾輪</kbd> 拉近 / 拉遠鏡頭</span>
    `;
  } else {
    hintBar.innerHTML = `
      <span class="hint-item lock-notice">俯瞰全室格局模式｜已停用人物移動</span>
      <span class="hint-item"><kbd class="kbd">滾輪</kbd> 縮放平面檢視比例</span>
      <span class="hint-item"><kbd class="kbd">1</kbd> 或 <kbd class="kbd">2</kbd> 返回室內繼續走動</span>
    `;
  }
}

function setPlanVisibility(isTopDown) {
  for (const o of ceilingObjects) {
    o.visible = !isTopDown;
  }
  for (const o of lintelObjects) {
    o.visible = !isTopDown;
  }
  indoorCeilingExtras.visible = !isTopDown;
}

function setMode(nextMode) {
  if (!["fps", "wow", "top"].includes(nextMode)) return;
  if (nextMode === currentMode && !transition.active) return;

  // Capture current camera pose for smooth transition
  transition.fromPos.copy(camera.position);
  transition.fromQuat.copy(camera.quaternion);
  transition.fromFov = camera.fov;
  transition.elapsed = 0;
  transition.active = true;

  // Release pointer lock whenever leaving FPS mode
  if (nextMode !== "fps" && document.pointerLockElement) {
    document.exitPointerLock();
  }

  // Clear all active movement inputs when entering Top-Down mode
  if (nextMode === "top") {
    keys.clear();
    dpadState.forward = false;
    dpadState.backward = false;
    dpadState.left = false;
    dpadState.right = false;
    document.querySelectorAll(".dpad-btn.is-pressed").forEach((el) => el.classList.remove("is-pressed"));
  }

  // Synchronize yaw smoothly between FPS and WoW
  if (currentMode === "fps" && nextMode === "wow") {
    charYaw = camYaw;
  } else if (currentMode === "wow" && nextMode === "fps") {
    camYaw = charYaw;
    fpsPitch = 0;
  }

  currentMode = nextMode;

  // Update UI active states
  for (const [btn, mode] of [
    [btnFps, "fps"],
    [btnWow, "wow"],
    [btnTop, "top"],
  ]) {
    const active = mode === currentMode;
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-selected", String(active));
  }

  const isTop = currentMode === "top";
  const isFps = currentMode === "fps";

  avatar.group.visible = !isFps;
  fpsCrosshair.classList.toggle("is-hidden", !isFps);
  container.classList.toggle("is-top-mode", isTop);

  // Strict enforcement: hide all movement controls in Top-Down mode
  touchDpad.classList.toggle("is-hidden", isTop);
  btnResetPos.classList.toggle("is-hidden", isTop);
  btnPointerLock.classList.toggle("is-hidden", !isFps);
  btnToggleLabels.classList.toggle("is-hidden", !isTop);

  setPlanVisibility(isTop);
  roomLabelsLayer.classList.toggle("is-visible", isTop && showPlanLabels);

  updateHintBar();
}

// --- Load Blender GLB & Navigation Data ---
async function initScene() {
  try {
    const baseUrl = import.meta.env.BASE_URL || "./";
    loadingDetail.textContent = "載入空間導航與碰撞邊界…";
    const navRes = await fetch(`${baseUrl}models/c_unit_nav.json`);
    if (!navRes.ok) throw new Error(`無法讀取 c_unit_nav.json (${navRes.status})`);
    navData = await navRes.json();

    charPos.x = navData.spawn.x;
    charPos.z = navData.spawn.z;
    charYaw = navData.spawn.yaw || 0;
    camYaw = charYaw;

    // Create floating HTML room labels for Top-Down mode
    for (const room of navData.rooms) {
      const tag = document.createElement("div");
      tag.className = "plan-room-label";
      if (room.name === "Bathroom_01_Ensuite") tag.classList.add("is-bath-ensuite");
      if (room.name === "Bathroom_02_Shared") tag.classList.add("is-bath-shared");
      tag.textContent = room.label;
      roomLabelsLayer.appendChild(tag);
      roomLabelEls.push({ el: tag, x: room.center_xz[0], z: room.center_xz[1] });
    }

    // Procedural architectural ceiling texture & materials for unmistakable indoor enclosure
    function createCeilingMaterials() {
      const c = document.createElement("canvas");
      c.width = 512;
      c.height = 512;
      const ctx = c.getContext("2d");
      ctx.fillStyle = "#eae4d7";
      ctx.fillRect(0, 0, 512, 512);

      // Subtle matte plaster micro-texture
      for (let i = 0; i < 6500; i++) {
        const x = (i * 73) % 512;
        const y = (i * 137) % 512;
        ctx.fillStyle = i % 2 === 0 ? "rgba(255,255,255,0.22)" : "rgba(150,138,120,0.14)";
        ctx.fillRect(x, y, 2, 2);
      }

      // Subtle architectural gypsum panel seams (gives natural perspective depth overhead)
      ctx.strokeStyle = "rgba(155, 143, 125, 0.34)";
      ctx.lineWidth = 2;
      ctx.strokeRect(1, 1, 510, 510);
      ctx.strokeStyle = "rgba(155, 143, 125, 0.18)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(256, 0);
      ctx.lineTo(256, 512);
      ctx.moveTo(0, 256);
      ctx.lineTo(512, 256);
      ctx.stroke();

      const ceilingTex = new THREE.CanvasTexture(c);
      ceilingTex.wrapS = THREE.RepeatWrapping;
      ceilingTex.wrapT = THREE.RepeatWrapping;
      ceilingTex.repeat.set(1.25, 1.25);
      ceilingTex.colorSpace = THREE.SRGBColorSpace;

      // Soft warm radial glow texture around ceiling downlights
      const hc = document.createElement("canvas");
      hc.width = 128;
      hc.height = 128;
      const hctx = hc.getContext("2d");
      const grad = hctx.createRadialGradient(64, 64, 8, 64, 64, 62);
      grad.addColorStop(0, "rgba(255, 232, 185, 0.55)");
      grad.addColorStop(0.45, "rgba(255, 226, 175, 0.2)");
      grad.addColorStop(1, "rgba(255, 226, 175, 0)");
      hctx.fillStyle = grad;
      hctx.fillRect(0, 0, 128, 128);
      const haloTex = new THREE.CanvasTexture(hc);
      haloTex.colorSpace = THREE.SRGBColorSpace;

      return {
        slabMat: new THREE.MeshStandardMaterial({
          color: 0xe6dfd1,
          map: ceilingTex,
          roughness: 0.9,
          metalness: 0.0,
          side: THREE.DoubleSide,
        }),
        soffitMat: new THREE.MeshStandardMaterial({
          color: 0xcbc0ae,
          roughness: 0.82,
          metalness: 0.02,
          side: THREE.DoubleSide,
        }),
        diffuserMat: new THREE.MeshStandardMaterial({
          color: 0xfff9ec,
          emissive: 0xffdca0,
          emissiveIntensity: 1.6,
          roughness: 0.25,
          side: THREE.DoubleSide,
        }),
        bezelMat: new THREE.MeshStandardMaterial({
          color: 0x2b2e33,
          roughness: 0.42,
          metalness: 0.65,
          side: THREE.DoubleSide,
        }),
        crownMat: new THREE.MeshStandardMaterial({
          color: 0x9e9280,
          roughness: 0.85,
        }),
        haloMat: new THREE.MeshBasicMaterial({
          map: haloTex,
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
        }),
      };
    }

    const ceilMats = createCeilingMaterials();
    const diffuserBoxes = [];

    loadingDetail.textContent = "載入 C_Unit_v2.glb 室內模型與材質…";
    const loader = new GLTFLoader();
    const gltf = await loader.loadAsync(`${baseUrl}models/C_Unit_v2.glb`);
    const root = gltf.scene;
    root.updateMatrixWorld(true);

    root.traverse((obj) => {
      const ud = obj.userData || {};
      const parentUd = obj.parent?.userData || {};
      const nameLower = (obj.name || "").toLowerCase();
      const parentNameLower = (obj.parent?.name || "").toLowerCase();

      const isDiffuser = nameLower.includes("diffuser") || parentNameLower.includes("diffuser");
      const isSoffitOrBeam =
        nameLower.includes("perimeter ceiling drop") ||
        parentNameLower.includes("perimeter ceiling drop") ||
        nameLower.includes("cross beam") ||
        parentNameLower.includes("cross beam");
      const isCeilingSlab =
        nameLower.includes("/ ceiling") || parentNameLower.includes("/ ceiling");
      const isBalconyCeiling =
        isCeilingSlab && (nameLower.includes("balcony") || parentNameLower.includes("balcony"));

      const isCeiling =
        Boolean(ud.is_ceiling || parentUd.is_ceiling) ||
        isDiffuser ||
        isSoffitOrBeam ||
        isCeilingSlab ||
        nameLower.includes("ceiling") ||
        parentNameLower.includes("ceiling");

      const isLintel =
        Boolean(ud.is_lintel || parentUd.is_lintel) ||
        nameLower.includes("lintel") ||
        parentNameLower.includes("lintel");

      if (isCeiling) ceilingObjects.push(obj);
      if (isLintel) lintelObjects.push(obj);

      if (obj.isMesh) {
        const isGlass =
          obj.material &&
          (obj.material.transparent ||
            (obj.material.name || "").toLowerCase().includes("glazing") ||
            (obj.material.name || "").toLowerCase().includes("reeded") ||
            (obj.material.name || "").toLowerCase().includes("curtain"));

        const isLampBulb = nameLower.includes("warm bulb") || parentNameLower.includes("warm bulb");

        // Enable shadow casting on ceilings & furniture so outdoor sunlight does not pierce through the roof indoors!
        obj.castShadow = !isGlass && !isDiffuser && !isLampBulb;
        obj.receiveShadow = true;

        if (isDiffuser) {
          obj.material = ceilMats.diffuserMat;
          const bbox = new THREE.Box3().setFromObject(obj);
          diffuserBoxes.push(bbox);
        } else if (isSoffitOrBeam) {
          obj.material = ceilMats.soffitMat;
        } else if (isCeilingSlab && !isBalconyCeiling) {
          obj.material = ceilMats.slabMat;
        } else if (obj.material && (obj.material.name || "").toLowerCase().includes("glazing")) {
          obj.material.transparent = true;
          obj.material.opacity = 0.28;
          obj.material.depthWrite = false;
        }

        // Collect solid walls/doors/ceilings to prevent WoW third-person camera clipping behind walls
        const colsCsv = String(ud.collections_csv || parentUd.collections_csv || "");
        if (
          !isGlass &&
          (colsCsv.includes("02_Walls") ||
            isCeilingSlab ||
            isSoffitOrBeam ||
            isLintel ||
            nameLower.includes("entry dark door") ||
            parentNameLower.includes("entry dark door"))
        ) {
          cameraBlockers.push(obj);
        }
      }
    });

    // Warm glow from the signature Dining Saucer Pendant Lamp (hidden in Top-Down mode via indoorCeilingExtras)
    const diningPendantLight = new THREE.PointLight(0xffebc2, 0.85, 6.5, 1.3);
    diningPendantLight.position.set(1.28 * 1.148752, 2.02, -4.38 * 1.148752);
    indoorCeilingExtras.add(diningPendantLight);

    // Add recessed downlight bezels + warm ceiling halos around each room diffuser
    const bezelGeo = new THREE.RingGeometry(0.086, 0.128, 32);
    bezelGeo.rotateX(Math.PI / 2);
    const haloGeo = new THREE.CircleGeometry(0.46, 32);
    haloGeo.rotateX(Math.PI / 2);

    for (const bbox of diffuserBoxes) {
      const cx = (bbox.min.x + bbox.max.x) * 0.5;
      const cz = (bbox.min.z + bbox.max.z) * 0.5;
      const bezel = new THREE.Mesh(bezelGeo, ceilMats.bezelMat);
      bezel.position.set(cx, bbox.min.y - 0.002, cz);
      indoorCeilingExtras.add(bezel);

      const halo = new THREE.Mesh(haloGeo, ceilMats.haloMat);
      halo.position.set(cx, 2.744, cz);
      indoorCeilingExtras.add(halo);
    }

    // Add crisp wall-to-ceiling shadow-gap crown molding around each room polygon (y = 2.74m)
    for (const room of navData.rooms) {
      const poly = room.polygon_xz;
      for (let i = 0; i < poly.length; i++) {
        const [x1, z1] = poly[i];
        const [x2, z2] = poly[(i + 1) % poly.length];
        const len = Math.hypot(x2 - x1, z2 - z1);
        if (len < 0.05) continue;
        const barGeo = new THREE.BoxGeometry(len, 0.028, 0.032);
        const bar = new THREE.Mesh(barGeo, ceilMats.crownMat);
        bar.position.set((x1 + x2) * 0.5, 2.738, (z1 + z2) * 0.5);
        bar.rotation.y = -Math.atan2(z2 - z1, x2 - x1);
        indoorCeilingExtras.add(bar);
      }
    }

    scene.add(root);

    // Sync initial avatar & camera state
    avatar.group.position.set(charPos.x, 0, charPos.z);
    avatar.group.rotation.y = charYaw;
    avatar.group.visible = false; // starts in FPS mode
    setPlanVisibility(false);
    updateCurrentRoomUI();
    updateHintBar();

    loadingOverlay.classList.add("is-loaded");
  } catch (err) {
    console.error("Failed to initialize 3D scene:", err);
    loadingDetail.textContent = `載入失敗：${err.message}`;
  }
}

function updateCurrentRoomUI() {
  if (!navData) return;
  const room = findRoomAt(charPos.x, charPos.z, navData.rooms);
  if (room) {
    roomBadge.textContent = room.label;
  }
}

// --- Input Listeners ---
btnFps.addEventListener("click", () => setMode("fps"));
btnWow.addEventListener("click", () => setMode("wow"));
btnTop.addEventListener("click", () => setMode("top"));

btnPointerLock.addEventListener("click", () => {
  if (currentMode === "fps") {
    renderer.domElement.requestPointerLock?.();
  }
});

document.addEventListener("pointerlockchange", () => {
  const locked = document.pointerLockElement === renderer.domElement;
  btnPointerLock.textContent = locked ? "已鎖定滑鼠 (Esc 解除)" : "鎖定滑鼠準星";
  updateHintBar();
});

btnToggleLabels.addEventListener("click", () => {
  showPlanLabels = !showPlanLabels;
  btnToggleLabels.textContent = showPlanLabels ? "隱藏房名標記" : "顯示房名標記";
  if (currentMode === "top") {
    roomLabelsLayer.classList.toggle("is-visible", showPlanLabels);
  }
});

btnResetPos.addEventListener("click", () => {
  if (currentMode === "top" || !navData) return;
  charPos.x = navData.spawn.x;
  charPos.z = navData.spawn.z;
  charYaw = navData.spawn.yaw || 0;
  camYaw = charYaw;
  fpsPitch = 0;
  updateCurrentRoomUI();
});

window.addEventListener("keydown", (e) => {
  if (e.target && ["INPUT", "TEXTAREA"].includes(e.target.tagName)) return;

  if (e.code === "Digit1" || e.code === "Numpad1") {
    setMode("fps");
    return;
  }
  if (e.code === "Digit2" || e.code === "Numpad2") {
    setMode("wow");
    return;
  }
  if (e.code === "Digit3" || e.code === "Numpad3") {
    setMode("top");
    return;
  }

  // Strictly ignore movement keys in Top-Down mode
  if (currentMode === "top") return;

  keys.add(e.code);
});

window.addEventListener("keyup", (e) => {
  keys.delete(e.code);
});

window.addEventListener("blur", () => {
  keys.clear();
  isLeftDragging = false;
  isRightDragging = false;
});

// Touch / On-screen D-Pad bindings
document.querySelectorAll(".dpad-btn").forEach((btn) => {
  const dir = btn.dataset.dir;
  const press = (ev) => {
    ev.preventDefault();
    if (currentMode === "top") return;
    dpadState[dir] = true;
    btn.classList.add("is-pressed");
  };
  const release = (ev) => {
    ev.preventDefault();
    dpadState[dir] = false;
    btn.classList.remove("is-pressed");
  };
  btn.addEventListener("pointerdown", press);
  btn.addEventListener("pointerup", release);
  btn.addEventListener("pointerleave", release);
  btn.addEventListener("pointercancel", release);
});

// Mouse / Pointer Look & Orbit
renderer.domElement.addEventListener("contextmenu", (e) => e.preventDefault());

renderer.domElement.addEventListener("pointerdown", (e) => {
  if (currentMode === "top") return;
  if (e.button === 2) {
    isRightDragging = true;
  } else if (e.button === 0) {
    isLeftDragging = true;
  }
  lastPointerX = e.clientX;
  lastPointerY = e.clientY;
});

window.addEventListener("pointerup", (e) => {
  if (e.button === 2) isRightDragging = false;
  if (e.button === 0) isLeftDragging = false;
});

window.addEventListener("mousemove", (e) => {
  if (currentMode === "top") return;

  const locked = document.pointerLockElement === renderer.domElement;
  if (currentMode === "fps") {
    if (locked) {
      camYaw -= e.movementX * 0.0023;
      fpsPitch = THREE.MathUtils.clamp(fpsPitch - e.movementY * 0.0021, -1.32, 1.32);
      charYaw = camYaw;
    } else if (isLeftDragging || isRightDragging) {
      const dx = e.clientX - lastPointerX;
      const dy = e.clientY - lastPointerY;
      lastPointerX = e.clientX;
      lastPointerY = e.clientY;
      camYaw -= dx * 0.0042;
      fpsPitch = THREE.MathUtils.clamp(fpsPitch - dy * 0.0036, -1.32, 1.32);
      charYaw = camYaw;
    }
  } else if (currentMode === "wow") {
    if (isLeftDragging || isRightDragging) {
      const dx = e.clientX - lastPointerX;
      const dy = e.clientY - lastPointerY;
      lastPointerX = e.clientX;
      lastPointerY = e.clientY;
      camYaw -= dx * 0.0048;
      wowPitch = THREE.MathUtils.clamp(wowPitch + dy * 0.0038, -0.42, 1.18);
      // WoW Right-Drag: steers character facing directly with camera!
      if (isRightDragging) {
        charYaw = camYaw;
      }
    }
  }
});

renderer.domElement.addEventListener(
  "wheel",
  (e) => {
    e.preventDefault();
    if (currentMode === "wow") {
      wowDist = THREE.MathUtils.clamp(wowDist + e.deltaY * 0.0022, 0.95, 3.8);
    } else if (currentMode === "top") {
      topZoomFactor = THREE.MathUtils.clamp(topZoomFactor + e.deltaY * 0.0007, 0.62, 1.45);
    }
  },
  { passive: false }
);

window.addEventListener("resize", () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// --- Movement & Camera Update Loop ---
function getTargetCameraPose(dt, moveSpeed) {
  const targetPos = tmpVecA;
  const targetQuat = tmpQuat;
  let targetFov = 62;

  if (currentMode === "fps") {
    camera.up.set(0, 1, 0);
    targetFov = 68;
    if (moveSpeed > 0.1) {
      headBobPhase += dt * (8.5 + moveSpeed * 1.1);
    }
    const bobOffset = moveSpeed > 0.1 ? Math.sin(headBobPhase) * 0.022 : 0;
    targetPos.set(charPos.x, EYE_HEIGHT + bobOffset, charPos.z);
    tmpEuler.set(fpsPitch, camYaw, 0, "YXZ");
    targetQuat.setFromEuler(tmpEuler);
  } else if (currentMode === "wow") {
    camera.up.set(0, 1, 0);
    targetFov = 60;
    const pivotX = charPos.x;
    const pivotY = 1.32;
    const pivotZ = charPos.z;

    // Camera offset behind character/orbit yaw (+Z rotated by camYaw)
    const horizDist = Math.cos(wowPitch) * wowDist;
    const offsetX = Math.sin(camYaw) * horizDist;
    const offsetY = Math.sin(wowPitch) * wowDist;
    const offsetZ = Math.cos(camYaw) * horizDist;

    tmpVecB.set(offsetX, offsetY, offsetZ);
    const desiredLen = tmpVecB.length();
    const rayDir = tmpVecB.clone().normalize();

    // Indoor Wall Anti-Clip Raycast (keeps character visible inside hallways & bathrooms)
    let safeDist = desiredLen;
    if (cameraBlockers.length > 0 && desiredLen > 0.2) {
      raycaster.set(new THREE.Vector3(pivotX, pivotY, pivotZ), rayDir);
      raycaster.near = 0.05;
      raycaster.far = desiredLen + 0.15;
      const hits = raycaster.intersectObjects(cameraBlockers, false);
      if (hits.length > 0) {
        safeDist = Math.max(0.46, hits[0].distance - 0.16);
      }
    }

    // Smoothly pull in fast, ease out gently
    const lerpRate = safeDist < wowSmoothedDist ? Math.min(1, dt * 18) : Math.min(1, dt * 6.5);
    wowSmoothedDist = THREE.MathUtils.lerp(wowSmoothedDist, safeDist, lerpRate);

    targetPos.set(
      pivotX + rayDir.x * wowSmoothedDist,
      THREE.MathUtils.clamp(pivotY + rayDir.y * wowSmoothedDist, 0.38, 2.56),
      pivotZ + rayDir.z * wowSmoothedDist
    );

    const lookMat = new THREE.Matrix4().lookAt(
      targetPos,
      new THREE.Vector3(pivotX, pivotY + 0.06, pivotZ),
      new THREE.Vector3(0, 1, 0)
    );
    targetQuat.setFromRotationMatrix(lookMat);
  } else {
    // Mode 3: Top-Down Floorplan Overview (matches original +Y up orientation: -Z is up on screen)
    targetFov = 46;
    const cx = navData ? navData.bounds.centerX : 1.11;
    const cz = navData ? navData.bounds.centerZ : -4.69;
    const height = computeBaseTopHeight() * topZoomFactor;

    targetPos.set(cx, height, cz);
    const lookMat = new THREE.Matrix4().lookAt(
      targetPos,
      new THREE.Vector3(cx, 0, cz),
      new THREE.Vector3(0, 0, -1)
    );
    targetQuat.setFromRotationMatrix(lookMat);
  }

  return { targetPos, targetQuat, targetFov };
}

function updateRoomLabelsProjection() {
  if (currentMode !== "top" || !showPlanLabels || roomLabelEls.length === 0) return;
  const w = window.innerWidth;
  const h = window.innerHeight;
  for (const item of roomLabelEls) {
    tmpVecB.set(item.x, 0.08, item.z);
    tmpVecB.project(camera);
    const sx = (tmpVecB.x * 0.5 + 0.5) * w;
    const sy = (-tmpVecB.y * 0.5 + 0.5) * h;
    item.el.style.left = `${sx}px`;
    item.el.style.top = `${sy}px`;
  }
}

let lastTime = performance.now();

function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;

  let actualMoveSpeed = 0;

  // Character movement ONLY in Mode 1 (FPS) and Mode 2 (WoW) — NEVER in Mode 3 (Top-Down)
  if (currentMode !== "top" && navData) {
    // Q/E keyboard smooth horizontal turn convenience
    if (keys.has("KeyQ")) {
      camYaw += dt * 1.9;
      if (currentMode === "fps") charYaw = camYaw;
    }
    if (keys.has("KeyE")) {
      camYaw -= dt * 1.9;
      if (currentMode === "fps") charYaw = camYaw;
    }

    let forwardInput = 0;
    let rightInput = 0;
    if (keys.has("KeyW") || keys.has("ArrowUp") || dpadState.forward) forwardInput += 1;
    if (keys.has("KeyS") || keys.has("ArrowDown") || dpadState.backward) forwardInput -= 1;
    if (keys.has("KeyD") || keys.has("ArrowRight") || dpadState.right) rightInput += 1;
    if (keys.has("KeyA") || keys.has("ArrowLeft") || dpadState.left) rightInput -= 1;

    if (forwardInput !== 0 || rightInput !== 0) {
      const len = Math.hypot(forwardInput, rightInput);
      forwardInput /= len;
      rightInput /= len;

      const sprinting = keys.has("ShiftLeft") || keys.has("ShiftRight");
      const speed = sprinting ? SPRINT_SPEED : WALK_SPEED;

      // Forward for yaw is (-sin(yaw), -cos(yaw)); Right for yaw is (cos(yaw), -sin(yaw))
      const fwdX = -Math.sin(camYaw);
      const fwdZ = -Math.cos(camYaw);
      const rgtX = Math.cos(camYaw);
      const rgtZ = -Math.sin(camYaw);

      const moveDirX = fwdX * forwardInput + rgtX * rightInput;
      const moveDirZ = fwdZ * forwardInput + rgtZ * rightInput;

      const targetX = charPos.x + moveDirX * speed * dt;
      const targetZ = charPos.z + moveDirZ * speed * dt;

      const prevX = charPos.x;
      const prevZ = charPos.z;
      const resolved = resolvePositionXZ(
        prevX,
        prevZ,
        targetX,
        targetZ,
        CHAR_RADIUS,
        navData.obstacles,
        navData.rooms
      );
      charPos.x = resolved.x;
      charPos.z = resolved.z;

      const movedDist = Math.hypot(charPos.x - prevX, charPos.z - prevZ);
      actualMoveSpeed = dt > 1e-5 ? movedDist / dt : 0;

      if (currentMode === "wow") {
        // Rotate avatar smoothly toward travel direction (unless right-dragging locks facing)
        if (!isRightDragging) {
          const desiredCharYaw = Math.atan2(-moveDirX, -moveDirZ);
          charYaw = lerpAngle(charYaw, desiredCharYaw, Math.min(1, dt * 13));
        }
        // Subtle gentle auto-follow of camera yaw when walking & not dragging mouse
        if (!isLeftDragging && !isRightDragging && Math.abs(rightInput) > 0.2) {
          camYaw = lerpAngle(camYaw, charYaw, Math.min(1, dt * 1.4));
        }
      } else {
        charYaw = camYaw;
      }

      updateCurrentRoomUI();
    }
  }

  // Update avatar world transform, room fill light, & animation
  avatar.group.position.set(charPos.x, 0, charPos.z);
  avatar.group.rotation.y = charYaw;
  explorerRoomLight.position.set(charPos.x, 2.38, charPos.z);
  avatar.update(dt, actualMoveSpeed);

  // Compute camera pose and handle smooth transitions between modes
  const { targetPos, targetQuat, targetFov } = getTargetCameraPose(dt, actualMoveSpeed);

  if (transition.active) {
    transition.elapsed += dt;
    const rawT = Math.min(1, transition.elapsed / transition.duration);
    const ease = rawT < 0.5 ? 4 * rawT * rawT * rawT : 1 - Math.pow(-2 * rawT + 2, 3) / 2;

    camera.position.lerpVectors(transition.fromPos, targetPos, ease);
    camera.quaternion.slerpQuaternions(transition.fromQuat, targetQuat, ease);
    camera.fov = THREE.MathUtils.lerp(transition.fromFov, targetFov, ease);
    camera.updateProjectionMatrix();

    if (rawT >= 1) {
      transition.active = false;
      if (currentMode === "top") {
        camera.up.set(0, 0, -1);
      } else {
        camera.up.set(0, 1, 0);
      }
    }
  } else {
    camera.position.copy(targetPos);
    camera.quaternion.copy(targetQuat);
    if (Math.abs(camera.fov - targetFov) > 0.05) {
      camera.fov = targetFov;
      camera.updateProjectionMatrix();
    }
  }

  updateRoomLabelsProjection();
  renderer.render(scene, camera);
}

// Expose state hook for verification
window.__appState = {
  get mode() {
    return currentMode;
  },
  get position() {
    return { x: Number(charPos.x.toFixed(3)), z: Number(charPos.z.toFixed(3)) };
  },
  get room() {
    return roomBadge.textContent;
  },
  get avatarVisible() {
    return avatar.group.visible;
  },
  get ceilingsVisible() {
    return ceilingObjects.length > 0 ? ceilingObjects[0].visible : null;
  },
  setMode,
};

initScene();
requestAnimationFrame(animate);
