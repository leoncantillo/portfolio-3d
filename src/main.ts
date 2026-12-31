import * as THREE from 'three/webgpu';
import RAPIER from '@dimforge/rapier3d-compat';
import { buildScenery } from './scenery.ts';
import { HEIGHT, loadLeon, type Gait } from './leon.ts';
import { groundHeight, height, isBlocked, zoneAt } from './world.ts';

const SPEED = { walk: 2.6, run: 6.5 };
const params = new URLSearchParams(location.search);
const zoneLabel = document.getElementById('zone')!;

async function start() {
  await RAPIER.init();
  const renderer = new THREE.WebGPURenderer({ antialias: true, forceWebGL: params.has('webgl') });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  await renderer.init();
  document.body.append(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xf2d9ae);
  scene.fog = new THREE.Fog(0xf2d9ae, 45, 110);
  scene.add(new THREE.HemisphereLight(0xfff1d6, 0x344f38, 1.6));
  const sun = new THREE.DirectionalLight(0xffd9a0, 2.2);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -25, right: 25, top: 25, bottom: -25 });
  scene.add(sun, sun.target);

  const physics = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  const canopies = buildScenery(scene, physics, RAPIER);

  const radius = 0.35;
  const half = HEIGHT / 2 - radius;
  // ?x=&z= spawns anywhere, to review a zone without walking there.
  let spawn = { x: Number(params.get('x') ?? 0), z: Number(params.get('z') ?? 2) };
  if (isBlocked(spawn.x, spawn.z)) spawn = { x: 0, z: 2 };
  const collider = physics.createCollider(RAPIER.ColliderDesc.capsule(half, radius)
    .setTranslation(spawn.x, groundHeight(spawn.x, spawn.z) + HEIGHT / 2 + 0.05, spawn.z));
  const controller = physics.createCharacterController(0.02);
  controller.enableAutostep(0.4, 0.2, false);
  controller.enableSnapToGround(0.5);
  physics.step();

  const leon = await loadLeon();
  scene.add(leon.root);

  const camera = new THREE.PerspectiveCamera(45, innerWidth / innerHeight, 0.1, 300);
  addEventListener('resize', () => {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  });

  const keys = new Set<string>();
  addEventListener('keydown', (event) => keys.add(event.code));
  addEventListener('keyup', (event) => keys.delete(event.code));
  addEventListener('blur', () => keys.clear());
  let yaw = Number(params.get('yaw') ?? 0);
  renderer.domElement.addEventListener('pointermove', (event) => {
    if (event.buttons) yaw -= event.movementX * 0.005;
  });
  const close = params.has('zoom');
  if (import.meta.env.DEV) {
    // Lets a script walk León along the paths with the real colliders.
    Object.assign(window, { village: { position: () => collider.translation(), face: (angle: number) => (yaw = angle) } });
  }
  const pressed = (...codes: string[]) => (codes.some((code) => keys.has(code)) ? 1 : 0);

  const timer = new THREE.Timer();
  const move = new THREE.Vector3();
  const target = new THREE.Vector3();
  const eye = new THREE.Vector3();
  let zoom = 0;
  let fall = 0;
  let first = true;
  const sightline = new THREE.Line3();
  const closest = new THREE.Vector3();

  renderer.setAnimationLoop((time) => {
    timer.update(time);
    const delta = Math.min(timer.getDelta(), 0.05);
    yaw += (pressed('KeyQ') - pressed('KeyE')) * 1.8 * delta;

    move.set(pressed('KeyD', 'ArrowRight') - pressed('KeyA', 'ArrowLeft'), 0,
      pressed('KeyS', 'ArrowDown') - pressed('KeyW', 'ArrowUp'));
    const gait: Gait = move.lengthSq() === 0 ? 'idle' : pressed('ShiftLeft', 'ShiftRight') ? 'run' : 'walk';
    if (gait !== 'idle') {
      move.normalize().applyAxisAngle(THREE.Object3D.DEFAULT_UP, yaw);
      const heading = Math.atan2(move.x, move.z);
      const turn = Math.atan2(Math.sin(heading - leon.root.rotation.y), Math.cos(heading - leon.root.rotation.y));
      leon.root.rotation.y += turn * Math.min(1, delta * 12);
      move.multiplyScalar(SPEED[gait] * delta);
    }

    const at = collider.translation();
    if (isBlocked(at.x + move.x, at.z)) move.x = 0;
    if (isBlocked(at.x, at.z + move.z)) move.z = 0;
    fall = controller.computedGrounded() ? 0 : fall - 9.81 * delta;
    controller.computeColliderMovement(collider, { x: move.x, y: (fall - 1) * delta, z: move.z });
    const moved = controller.computedMovement();
    const next = { x: at.x + moved.x, y: at.y + moved.y, z: at.z + moved.z };
    // Sliding along a collider can end somewhere the requested move did not.
    if (isBlocked(next.x, next.z)) Object.assign(next, { x: at.x, z: at.z });
    collider.setTranslation(next);
    physics.step();

    leon.root.position.set(next.x, next.y - HEIGHT / 2, next.z);
    leon.update(delta, gait);

    const zone = zoneAt(next.x, next.z);
    zoneLabel.textContent = zone?.name ?? 'Bosque';
    // Hybrid camera: pulls up and back to show a zone.
    zoom = THREE.MathUtils.damp(zoom, zone ? 1 : 0, 2, delta);
    target.set(next.x, next.y + 0.5, next.z);
    eye.set(0, 4.5 + zoom * 4, 7.5 + zoom * 5).applyAxisAngle(THREE.Object3D.DEFAULT_UP, yaw).add(target);
    eye.y = Math.max(eye.y, height(eye.x, eye.z) + 1);
    if (close) eye.set(0, 0.4, 2.6).applyAxisAngle(THREE.Object3D.DEFAULT_UP, yaw).add(target);
    camera.position.lerp(eye, first ? 1 : 1 - Math.exp(-8 * delta));
    first = false;
    camera.lookAt(target);
    // Hide the tree tops that would cover León.
    sightline.set(camera.position, target);
    for (const canopy of canopies) {
      sightline.closestPointToPoint(canopy.position, true, closest);
      const reach = (canopy.geometry as THREE.IcosahedronGeometry).parameters.radius + 1.5;
      canopy.visible = closest.distanceTo(canopy.position) > reach;
    }
    sun.position.set(next.x + 18, next.y + 22, next.z + 10);
    sun.target.position.copy(target);
    renderer.render(scene, camera);
  });
}

start().catch((error) => {
  console.error(error);
  zoneLabel.textContent = 'No se pudo cargar el mundo. Revisa la consola.';
});
