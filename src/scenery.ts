import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { DECKS, LAKE, PATHS, RIVER, RIVER_HALF_WIDTH, WATER_LEVEL, WORLD_RADIUS,
  ZONES, distanceToLine, height, isBlocked, type Point } from './world.ts';

export const PALETTE = { forest: 0x344f38, moss: 0x78945b, wood: 0xa77b52, stone: 0xa9b2a3, tech: 0x83d9ce, water: 0x4f9bb0 };

const material = (color: number) => new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 1 });

// Deterministic, so the map is the same on every load.
let seed = 7;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

export function buildScenery(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const size = (WORLD_RADIUS + 16) * 2;
  const ground = new THREE.PlaneGeometry(size, size, 160, 160).rotateX(-Math.PI / 2);
  const position = ground.attributes.position as THREE.BufferAttribute;
  const colors: number[] = [];
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i);
    const z = position.getZ(i);
    position.setY(i, height(x, z));
    const onPath = PATHS.some((path) => distanceToLine(x, z, path) < 1.3);
    const rocky = Math.hypot(x, z) > WORLD_RADIUS;
    colors.push(...new THREE.Color(onPath ? PALETTE.wood : rocky ? PALETTE.stone : PALETTE.moss).toArray());
  }
  ground.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  ground.computeVertexNormals();
  const terrain = new THREE.Mesh(ground, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 1 }));
  terrain.receiveShadow = true;
  scene.add(terrain);
  physics.createCollider(rapier.ColliderDesc.trimesh(
    new Float32Array(position.array), new Uint32Array(ground.index!.array)));

  const add = (geometry: THREE.BufferGeometry, color: number, x: number, y: number, z: number) => {
    const mesh = new THREE.Mesh(geometry, material(color));
    mesh.position.set(x, y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    scene.add(mesh);
    return mesh;
  };
  /** Box standing on the terrain, with its collider. */
  const block = ([x, z]: Point, [w, h, d]: [number, number, number], color: number) => {
    const y = height(x, z) + h / 2;
    add(new THREE.BoxGeometry(w, h, d), color, x, y, z);
    physics.createCollider(rapier.ColliderDesc.cuboid(w / 2, h / 2, d / 2).setTranslation(x, y, z));
  };
  const canopies: THREE.Mesh[] = [];
  const trunk = ([x, z]: Point, radius: number, h: number) => {
    const y = height(x, z);
    add(new THREE.CylinderGeometry(radius * 0.7, radius, h, 7), PALETTE.wood, x, y + h / 2, z);
    canopies.push(add(new THREE.IcosahedronGeometry(radius * 4, 0), PALETTE.forest, x, y + h + radius * 2, z));
    physics.createCollider(rapier.ColliderDesc.cylinder(h / 2, radius).setTranslation(x, y + h / 2, z));
  };

  // Water and crossings.
  const water = new THREE.MeshStandardMaterial({ color: PALETTE.water, transparent: true, opacity: 0.85, roughness: 0.3 });
  const disc = (x: number, z: number, radius: number) => {
    const mesh = new THREE.Mesh(new THREE.CircleGeometry(radius, 20).rotateX(-Math.PI / 2), water);
    mesh.position.set(x, WATER_LEVEL, z);
    scene.add(mesh);
  };
  disc(...LAKE.at, LAKE.radius);
  for (let i = 1; i < RIVER.length; i++) {
    for (let t = 0; t < 1; t += 0.08) {
      disc(RIVER[i - 1][0] + (RIVER[i][0] - RIVER[i - 1][0]) * t,
        RIVER[i - 1][1] + (RIVER[i][1] - RIVER[i - 1][1]) * t, RIVER_HALF_WIDTH);
    }
  }
  for (const { at: [x, z], halfX, halfZ } of DECKS) {
    add(new THREE.BoxGeometry(halfX * 2, 0.3, halfZ * 2), PALETTE.wood, x, -0.12, z);
    physics.createCollider(rapier.ColliderDesc.cuboid(halfX, 0.15, halfZ).setTranslation(x, -0.12, z));
  }

  // Plaza: great tree, fountain, benches, info kiosk.
  trunk([-3, -4], 1.1, 7);
  block([4, 3], [2.4, 0.7, 2.4], PALETTE.stone);
  block([-5, 3], [2.2, 0.5, 0.7], PALETTE.wood);
  block([5, -4], [2, 2.4, 1.6], PALETTE.wood);
  // Cave: rock shell open to the south-east.
  block([-31, -22], [3, 6, 12], PALETTE.stone);
  block([-26, -28], [12, 6, 3], PALETTE.stone);
  block([-21, -26], [2.5, 4, 3], PALETTE.stone);
  block([-29, -16], [3, 4, 2.5], PALETTE.stone);
  block([-28, -24], [1.2, 1.8, 3], PALETTE.tech);
  // Workshop: cabin and six project benches.
  block([35, -5], [7, 4.5, 8], PALETTE.wood);
  for (const [x, z] of [[27, -7], [27, -3], [31, 9], [31, 5], [35, 4], [31, -10]] as Point[]) {
    block([x, z], [1.6, 0.9, 1.6], PALETTE.tech);
  }
  // Tower on the hill.
  trunk([5, -38], 0.9, 12);
  block([2, -38], [3, 9, 3], PALETTE.wood);
  add(new THREE.ConeGeometry(1.6, 2, 8), PALETTE.tech, 2, height(2, -38) + 10, -38);
  // Lake: water wheel and year posts.
  const wheel = add(new THREE.TorusGeometry(2.2, 0.35, 6, 14), PALETTE.wood, -10, 0.8, 26);
  wheel.rotation.y = Math.PI / 3;
  for (const x of [-4, 0, 4]) block([x, 44], [0.4, 1.4, 0.4], PALETTE.wood);

  // Zone markers and forest.
  for (const { at: [x, z] } of ZONES) {
    const marker = add(new THREE.OctahedronGeometry(0.5), PALETTE.tech, x, height(x, z) + 8, z);
    marker.castShadow = false;
  }
  for (let planted = 0; planted < 150;) {
    const angle = random() * Math.PI * 2;
    const radius = 10 + random() * (WORLD_RADIUS - 8);
    const x = Math.cos(angle) * radius;
    const z = Math.sin(angle) * radius;
    const clear = ZONES.every(({ at, radius: r }) => Math.hypot(x - at[0], z - at[1]) > r)
      && PATHS.every((path) => distanceToLine(x, z, path) > 3)
      && distanceToLine(x, z, RIVER) > 4 && Math.hypot(x - LAKE.at[0], z - LAKE.at[1]) > LAKE.radius + 2
      && !isBlocked(x, z);
    if (!clear) continue;
    trunk([x, z], 0.3 + random() * 0.25, 2 + random() * 2.5);
    planted++;
  }
  return canopies;
}
