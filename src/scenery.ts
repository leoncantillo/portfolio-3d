import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { DECKS, LAKE, PATHS, RIVER, RIVER_HALF_WIDTH, WATER_LEVEL, WORLD_RADIUS,
  ZONES, distanceToLine, height, isBlocked, type Point } from './world.ts';
import { nightGlow, toon, waterMaterial } from './toon.ts';
import { STANDS } from './layout.ts';
import type { Tree } from './plaza.ts';
import { PARK_AT, PARK_TREES, nearPark } from './park-data.ts';
import { PLAZA } from './layout.ts';

export const PALETTE = { forest: 0x344f38, moss: 0x78945b, wood: 0xa77b52, stone: 0xa9b2a3, tech: 0x83d9ce, water: 0x4f9bb0 };

const material = (color: number) => toon(color);
const GROUND_PIXELS = 768;

/** Painted ground: soft path edges independent of the mesh resolution. */
function groundTexture(size: number) {
  const data = new Uint8Array(GROUND_PIXELS * GROUND_PIXELS * 4);
  const [grass, patch, path, rock] = [0x6f8a48, 0x7f9a50, 0xab8f68, PALETTE.stone]
    .map((hex) => [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255]);
  for (let j = 0; j < GROUND_PIXELS; j++) {
    for (let i = 0; i < GROUND_PIXELS; i++) {
      const x = -size / 2 + ((i + 0.5) * size) / GROUND_PIXELS;
      const z = size / 2 - ((j + 0.5) * size) / GROUND_PIXELS;
      const wobble = Math.sin(x * 2.3 + Math.sin(z * 1.7)) * 0.14 + Math.sin(z * 3.1 + x) * 0.08;
      const distance = Math.min(...PATHS.map((line) => distanceToLine(x, z, line))) + wobble;
      const onPath = Math.max(0, Math.min(1, (1.45 - distance) / 0.3));
      const base = Math.hypot(x, z) > WORLD_RADIUS ? rock
        : Math.sin(x * 0.55) * Math.sin(z * 0.47) + Math.sin((x + z) * 0.31) > 0.45 ? patch : grass;
      data.set([...base.map((c, k) => Math.round(c + (path[k] - c) * onPath)), 255], (j * GROUND_PIXELS + i) * 4);
    }
  }
  const map = new THREE.DataTexture(data, GROUND_PIXELS, GROUND_PIXELS);
  map.colorSpace = THREE.SRGBColorSpace;
  map.magFilter = map.minFilter = THREE.LinearFilter;
  map.needsUpdate = true;
  return map;
}

// Deterministic, so the map is the same on every load.
let seed = 7;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

export function buildScenery(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const size = (WORLD_RADIUS + 16) * 2;
  const ground = new THREE.PlaneGeometry(size, size, 160, 160).rotateX(-Math.PI / 2);
  const position = ground.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < position.count; i++) position.setY(i, height(position.getX(i), position.getZ(i)));
  ground.computeVertexNormals();
  const terrain = new THREE.Mesh(ground, nightGlow(toon(0xffffff, { map: groundTexture(size) })));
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
  const forest: Tree[] = [];
  const trunk = ([x, z]: Point, radius: number) => {
    forest.push({ at: [x, z], scale: 0.75 + radius, turn: random() * 6.28, kind: Math.floor(random() * 3) });
    physics.createCollider(rapier.ColliderDesc.cylinder(1.5, radius).setTranslation(x, height(x, z) + 1.5, z));
  };

  // Water and crossings.
  const water = waterMaterial();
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

  // Cave: rock shell open to the south-east.
  block([-31, -22], [3, 6, 12], PALETTE.stone);
  block([-26, -28], [12, 6, 3], PALETTE.stone);
  block([-21, -26], [2.5, 4, 3], PALETTE.stone);
  block([-29, -16], [3, 4, 2.5], PALETTE.stone);
  block([-28, -24], [1.2, 1.8, 3], PALETTE.tech);
  // Workshop: the shed is in workshop.ts; six project stands here.
  for (const [x, z] of STANDS) {
    block([x, z], [1.6, 0.9, 1.6], PALETTE.tech);
  }
  // Tower on the hill.
  trunk([5, -38], 0.55);
  block([2, -38], [3, 9, 3], PALETTE.wood);
  add(new THREE.ConeGeometry(1.6, 2, 8), PALETTE.tech, 2, height(2, -38) + 10, -38);
  // Lake: water wheel and year posts.
  const wheel = add(new THREE.TorusGeometry(2.2, 0.35, 6, 14), PALETTE.wood, -10, 0.8, 26);
  wheel.rotation.y = Math.PI / 3;
  for (const x of [-4, 0, 4]) block([x, 44], [0.4, 1.4, 0.4], PALETTE.wood);

  // Trees around the calisthenics park, placed by hand so they screen it.
  for (const [dx, dz] of PARK_TREES) trunk([PARK_AT[0] + dx, PARK_AT[1] + dz], 0.35);

  // Forest around the valley.
  for (let planted = 0; planted < 150;) {
    const angle = random() * Math.PI * 2;
    const radius = 10 + random() * (WORLD_RADIUS - 8);
    const x = Math.cos(angle) * radius;
    const z = Math.sin(angle) * radius;
    const clear = !nearPark(x, z, 2) && ZONES.every(({ at, radius: r }) => Math.hypot(x - at[0], z - at[1]) > r)
      && PATHS.every((path) => distanceToLine(x, z, path) > 3)
      && distanceToLine(x, z, RIVER) > 4 && Math.hypot(x - LAKE.at[0], z - LAKE.at[1]) > LAKE.radius + 2
      && !isBlocked(x, z);
    if (!clear) continue;
    // Trees never grow into each other or into the plaza props.
    if (forest.some(({ at }) => Math.hypot(x - at[0], z - at[1]) < 2.6)) continue;
    if (PLAZA.some(({ at }) => Math.hypot(x - at[0], z - at[1]) < 2.4)) continue;
    trunk([x, z], 0.25 + random() * 0.25);
    planted++;
  }
  return forest;
}
