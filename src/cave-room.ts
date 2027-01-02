// Inside the cave: a separate scene seen whole from its open front (tools/build_cave_room.py).
import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/cave-room.glb?url';
import { propMaterials } from './toon.ts';
import { createBeacons } from './beacons.ts';
import { skillTitle } from './i18n.ts';
import type { SkillGroup } from './skill-data.ts';
import { ARRIVAL, ROOM_AT, SCREENS, roomDistance, roomStep, roomZoom } from './cave-room-data.ts';
import type { Point } from './world.ts';

/** Bulbs and screens give their own light: the hour outside does not reach them. */
const OWN_LIGHT: Record<string, number> = { warm: 0xffd9a0 };

const LIGHTS: [x: number, y: number, z: number, color: number, power: number][] = [
  [0, 3.35, -0.5, 0xffb866, 26], [0, 1.9, -2.6, 0x6fb8ff, 7], [-3.8, 2.4, 0.5, 0xff9a4a, 9], [3.8, 2.4, 0.5, 0x7fe0d0, 7],
];

export async function loadCaveRoom() {
  const { scene: model } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
  const movers: { part: THREE.Object3D; kind: string; y: number; scale: THREE.Vector3 }[] = [];
  model.traverse((object) => {
    const kind = /^(Spin|Bob|Beat)_/.exec(object.name)?.[1];
    if (kind) movers.push({ part: object, kind, y: object.position.y, scale: object.scale.clone() });
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    const { name } = mesh.material as THREE.Material;
    mesh.material = name in OWN_LIGHT ? new THREE.MeshBasicNodeMaterial({ color: OWN_LIGHT[name] }) : materials[name] ?? mesh.material;
    mesh.castShadow = mesh.receiveShadow = true;
  });

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x140d0a);
  const room = new THREE.Group();
  room.position.set(ROOM_AT, 0, 0);
  room.add(model);
  room.add(new THREE.HemisphereLight(0xbfa98c, 0x2a1c14, 1.1));
  for (const [x, y, z, color, power] of LIGHTS) {
    const light = new THREE.PointLight(color, power, 11);
    light.position.set(x, y, z);
    room.add(light);
  }
  scene.add(room);

  // One screen per group of skills, drawn here so it follows the language and the live list.
  const screens = SCREENS.map(([x, y, z]) => {
    const canvas = document.createElement('canvas');
    [canvas.width, canvas.height] = [440, 260];
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.65), new THREE.MeshBasicNodeMaterial({ map: texture }));
    mesh.position.set(x, y, z);
    room.add(mesh);
    return { context: canvas.getContext('2d')!, texture, mesh };
  });

  const beacons = createBeacons();
  beacons.add(room, 0, -2.5, 0, 2.5);
  let at: Point = ARRIVAL;
  let elapsed = 0;
  let since = 0;
  let share = 1;
  const focus = new THREE.Vector3();

  return {
    scene,
    show(groups: SkillGroup[]) {
      screens.forEach(({ context, texture }, index) => {
        const group = groups[index];
        context.fillStyle = '#122a52';
        context.fillRect(0, 0, 440, 260);
        context.fillStyle = '#d9f4ef';
        context.textBaseline = 'middle';
        context.font = 'bold 40px ui-monospace, Menlo, Consolas, monospace';
        context.fillText(group ? skillTitle(group) : '…', 22, 40, 396);
        context.font = '27px ui-monospace, Menlo, Consolas, monospace';
        group?.skills.slice(0, 10).forEach(({ label }, i) => context.fillText(label, 22 + (i % 2) * 210, 98 + Math.floor(i / 2) * 36, 196));
        texture.needsUpdate = true;
      });
    },
    /** Puts León (and the camera) at the entrance. */
    enter(leon: THREE.Object3D) {
      at = ARRIVAL;
      since = 0;
      share = 1;
      focus.set(0, 1.3, -0.4);
      room.add(leon);
      leon.position.set(at[0], 0, at[1]);
      leon.rotation.y = Math.PI;
    },
    at: () => at,
    /** Whether a tap's ray lands on one of the monitors. */
    tapped: (ray: THREE.Raycaster) => ray.intersectObjects(screens.map(({ mesh }) => mesh)).length > 0,
    /** One frame: `move` is León's step in metres, `turn` the visitor's sideways look. */
    update(delta: number, leon: THREE.Object3D, move: THREE.Vector3, camera: THREE.PerspectiveCamera, turn: number, zoom: number) {
      elapsed += delta;
      beacons.update(delta);
      at = roomStep(at, move.x, move.z);
      leon.position.set(at[0], 0, at[1]);
      for (const { part, kind, y, scale } of movers) {
        if (kind === 'Spin') part.rotation.z += delta * 5;
        else if (kind === 'Bob') part.position.y = y + Math.sin(elapsed * 2) * 0.03;
        else part.scale.copy(scale).multiplyScalar(1 + Math.sin(elapsed * 3) * 0.06);
      }
      since += delta;
      share = THREE.MathUtils.damp(share, roomZoom(camera.aspect, zoom, since), 2.5, delta);
      const distance = roomDistance(camera.aspect, camera.fov) * share;
      const yaw = THREE.MathUtils.clamp(turn, -0.35, 0.35);
      // Closer than the whole room, the view follows León.
      const follow = Math.max(0, Math.min(1, (1 - share) * 2.2));
      focus.x = THREE.MathUtils.damp(focus.x, at[0] * follow * 0.85, 5, delta);
      focus.z = THREE.MathUtils.damp(focus.z, THREE.MathUtils.lerp(-0.4, at[1] - 1.2, follow * 0.6), 5, delta);
      camera.position.set(ROOM_AT + focus.x + Math.sin(yaw) * distance, 1.6 + distance * 0.34, focus.z + 0.4 + Math.cos(yaw) * distance);
      camera.lookAt(ROOM_AT + focus.x, 1.3, focus.z);
    },
  };
}
