import * as THREE from "three";

/**
 * Stylized 3D Explorer Avatar for Third-Person (WoW) and Top-Down views.
 * Forward direction in local space is -Z (matching Three.js yaw=0 convention).
 */
export function createExplorerAvatar() {
  const group = new THREE.Group();
  group.name = "ExplorerAvatar";

  const jacketMat = new THREE.MeshStandardMaterial({
    color: 0x2f5d62,
    roughness: 0.65,
    metalness: 0.05,
  });
  const accentMat = new THREE.MeshStandardMaterial({
    color: 0xd4a36a,
    roughness: 0.5,
    metalness: 0.1,
  });
  const pantsMat = new THREE.MeshStandardMaterial({
    color: 0x26292e,
    roughness: 0.78,
  });
  const skinMat = new THREE.MeshStandardMaterial({
    color: 0xf0c7a8,
    roughness: 0.6,
  });
  const hairMat = new THREE.MeshStandardMaterial({
    color: 0x231d19,
    roughness: 0.8,
  });
  const shoeMat = new THREE.MeshStandardMaterial({
    color: 0xf2efe9,
    roughness: 0.55,
  });
  const darkEyeMat = new THREE.MeshStandardMaterial({
    color: 0x15171a,
    roughness: 0.3,
  });

  // Soft ground ring + facing chevron (makes character + facing clear from both 3rd-person & top-down)
  const ringGeo = new THREE.RingGeometry(0.21, 0.27, 32);
  ringGeo.rotateX(-Math.PI / 2);
  const ringMat = new THREE.MeshBasicMaterial({
    color: 0xd4a36a,
    transparent: true,
    opacity: 0.75,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const groundRing = new THREE.Mesh(ringGeo, ringMat);
  groundRing.position.y = 0.015;
  group.add(groundRing);

  // Facing pointer triangle on ground (-Z forward)
  const arrowShape = new THREE.Shape();
  arrowShape.moveTo(0, 0.38);
  arrowShape.lineTo(-0.09, 0.26);
  arrowShape.lineTo(0.09, 0.26);
  arrowShape.closePath();
  const arrowGeo = new THREE.ShapeGeometry(arrowShape);
  arrowGeo.rotateX(-Math.PI / 2);
  const groundArrow = new THREE.Mesh(arrowGeo, ringMat);
  groundArrow.position.y = 0.016;
  group.add(groundArrow);

  // Pelvis / Body root for subtle walk bobbing
  const bodyRoot = new THREE.Group();
  group.add(bodyRoot);

  // Torso (rounded capsule/box)
  const torsoGeo = new THREE.CapsuleGeometry(0.16, 0.34, 8, 16);
  const torso = new THREE.Mesh(torsoGeo, jacketMat);
  torso.position.y = 0.96;
  torso.scale.set(1.08, 1, 0.78);
  torso.castShadow = true;
  torso.receiveShadow = true;
  bodyRoot.add(torso);

  // Backpack (gives great silhouette from behind in WoW view!)
  const packGeo = new THREE.BoxGeometry(0.24, 0.3, 0.12);
  const backpack = new THREE.Mesh(packGeo, accentMat);
  backpack.position.set(0, 0.98, 0.16);
  backpack.castShadow = true;
  bodyRoot.add(backpack);

  // Collar / scarf ring
  const scarfGeo = new THREE.TorusGeometry(0.115, 0.035, 8, 20);
  scarfGeo.rotateX(Math.PI / 2);
  const scarf = new THREE.Mesh(scarfGeo, accentMat);
  scarf.position.y = 1.22;
  bodyRoot.add(scarf);

  // Head group
  const headGroup = new THREE.Group();
  headGroup.position.y = 1.41;
  bodyRoot.add(headGroup);

  const headGeo = new THREE.SphereGeometry(0.145, 20, 16);
  const head = new THREE.Mesh(headGeo, skinMat);
  head.castShadow = true;
  headGroup.add(head);

  // Hair cap
  const hairGeo = new THREE.SphereGeometry(0.153, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.58);
  const hair = new THREE.Mesh(hairGeo, hairMat);
  hair.position.y = 0.015;
  hair.rotation.x = 0.18;
  hair.castShadow = true;
  headGroup.add(hair);

  // Eyes on -Z face
  const eyeGeo = new THREE.SphereGeometry(0.018, 8, 8);
  const leftEye = new THREE.Mesh(eyeGeo, darkEyeMat);
  leftEye.position.set(-0.048, 0.01, -0.132);
  const rightEye = new THREE.Mesh(eyeGeo, darkEyeMat);
  rightEye.position.set(0.048, 0.01, -0.132);
  headGroup.add(leftEye, rightEye);

  // Articulated Arms
  function makeArm(side) {
    const pivot = new THREE.Group();
    pivot.position.set(side * 0.22, 1.15, 0);
    const upperGeo = new THREE.CapsuleGeometry(0.048, 0.28, 6, 10);
    const armMesh = new THREE.Mesh(upperGeo, jacketMat);
    armMesh.position.y = -0.17;
    armMesh.castShadow = true;

    const handGeo = new THREE.SphereGeometry(0.046, 10, 10);
    const handMesh = new THREE.Mesh(handGeo, skinMat);
    handMesh.position.y = -0.34;
    pivot.add(armMesh, handMesh);
    return pivot;
  }

  const leftArm = makeArm(-1);
  const rightArm = makeArm(1);
  bodyRoot.add(leftArm, rightArm);

  // Articulated Legs
  function makeLeg(side) {
    const pivot = new THREE.Group();
    pivot.position.set(side * 0.095, 0.68, 0);

    const legGeo = new THREE.CapsuleGeometry(0.062, 0.42, 6, 12);
    const legMesh = new THREE.Mesh(legGeo, pantsMat);
    legMesh.position.y = -0.28;
    legMesh.castShadow = true;

    const shoeGeo = new THREE.BoxGeometry(0.11, 0.085, 0.21);
    const shoeMesh = new THREE.Mesh(shoeGeo, shoeMat);
    shoeMesh.position.set(0, -0.54, -0.035);
    shoeMesh.castShadow = true;

    pivot.add(legMesh, shoeMesh);
    return pivot;
  }

  const leftLeg = makeLeg(-1);
  const rightLeg = makeLeg(1);
  bodyRoot.add(leftLeg, rightLeg);

  let walkPhase = 0;
  let idleTime = 0;

  function update(dt, moveSpeed) {
    idleTime += dt;
    if (moveSpeed > 0.05) {
      const freq = 6.5 + moveSpeed * 1.6;
      walkPhase += dt * freq;
      const swing = Math.min(0.68, 0.25 + moveSpeed * 0.14);
      leftLeg.rotation.x = Math.sin(walkPhase) * swing;
      rightLeg.rotation.x = -Math.sin(walkPhase) * swing;
      leftArm.rotation.x = -Math.sin(walkPhase) * swing * 0.85;
      rightArm.rotation.x = Math.sin(walkPhase) * swing * 0.85;
      leftArm.rotation.z = -0.06;
      rightArm.rotation.z = 0.06;
      bodyRoot.position.y = Math.abs(Math.cos(walkPhase)) * 0.032;
    } else {
      // Smoothly damp limbs back to relaxed idle stance
      const damp = Math.min(1, dt * 10);
      leftLeg.rotation.x *= 1 - damp;
      rightLeg.rotation.x *= 1 - damp;
      leftArm.rotation.x *= 1 - damp;
      rightArm.rotation.x *= 1 - damp;
      leftArm.rotation.z = -0.05 + Math.sin(idleTime * 1.8) * 0.015;
      rightArm.rotation.z = 0.05 - Math.sin(idleTime * 1.8) * 0.015;
      bodyRoot.position.y = Math.sin(idleTime * 2.2) * 0.01;
    }
  }

  return {
    group,
    update,
  };
}
