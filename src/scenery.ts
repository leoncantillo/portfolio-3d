import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { DECKS, LAKE, PATHS, RIVER, RIVER_HALF_WIDTH, WATER_LEVEL, WORLD_RADIUS,
  GROUND_CELLS, GROUND_SIZE, ZONES, distanceToLine, height, isBlocked, type Point } from './world.ts';
import { nightGlow, toon, waterMaterial } from './toon.ts';
import { massif, nearestSample } from './mountain.ts';
import { buildMountain } from './mountain-scenery.ts';
import { plantForest } from './forest.ts';
import { STANDS } from './layout.ts';
import type { Tree } from './plaza.ts';

export const PALETTE = { forest: 0x344f38, moss: 0x78945b, wood: 0xa77b52, stone: 0xa9b2a3, tech: 0x83d9ce, water: 0x4f9bb0 };

const material = (color: number) => toon(color);
const GROUND_PIXELS = 768;

/** Painted ground: soft path edges independent of the mesh resolution. */
function groundTexture(size: number) {
  const data = new Uint8Array(GROUND_PIXELS * GROUND_PIXELS * 4);
  const [grass, patch, path, rock, mud, earth] = [0x6f8a48, 0x7f9a50, 0xab8f68, PALETTE.stone, 0x7a5a3a, 0x4a3526]
    .map((hex) => [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255]);
  for (let j = 0; j < GROUND_PIXELS; j++) {
    for (let i = 0; i < GROUND_PIXELS; i++) {
      const x = -size / 2 + ((i + 0.5) * size) / GROUND_PIXELS;
      const z = size / 2 - ((j + 0.5) * size) / GROUND_PIXELS;
      const wobble = Math.sin(x * 2.3 + Math.sin(z * 1.7)) * 0.14 + Math.sin(z * 3.1 + x) * 0.08;
      const distance = Math.min(...PATHS.map((line) => distanceToLine(x, z, line))) + wobble;
      const onPath = Math.max(0, Math.min(1, (1.45 - distance) / 0.3));
      const meadow = Math.sin(x * 0.55) * Math.sin(z * 0.47) + Math.sin((x + z) * 0.31) > 0.45 ? patch : grass;
      let base = Math.hypot(x, z) > WORLD_RADIUS ? rock : meadow;
      const tall = massif(x, z);
      if (tall > 0.15) {
        // By slope: grass on the gentle ground, mud where it is steep, dark earth where steeper.
        const slope = Math.hypot(massif(x + 0.4, z) - massif(x - 0.4, z), massif(x, z + 0.4) - massif(x, z - 0.4)) / 0.8;
        const speckle = Math.sin(x * 3.7 + z * 1.9) * Math.sin(z * 4.3 - x) * 0.18;
        const wet = x < -31 && z < -9 && nearestSample(x, z).distance < 2;
        base = wet || slope + speckle > 1.35 ? earth : slope + speckle > 0.75 || tall < 0.9 ? mud : meadow;
      }
      data.set([...base.map((c, k) => Math.round(c + (path[k] - c) * onPath)), 255], (j * GROUND_PIXELS + i) * 4);
    }
  }
  const map = new THREE.DataTexture(data, GROUND_PIXELS, GROUND_PIXELS);
  map.colorSpace = THREE.SRGBColorSpace;
  map.magFilter = map.minFilter = THREE.LinearFilter;
  map.needsUpdate = true;
  return map;
}

export function buildScenery(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const size = GROUND_SIZE;
  const ground = new THREE.PlaneGeometry(size, size, GROUND_CELLS, GROUND_CELLS).rotateX(-Math.PI / 2);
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

  // Workshop: the shed is in workshop.ts; six project stands here.
  for (const [x, z] of STANDS) {
    block([x, z], [1.6, 0.9, 1.6], PALETTE.tech);
  }
  // Tower on the hill.
  block([2, -38], [3, 9, 3], PALETTE.wood);
  add(new THREE.ConeGeometry(1.6, 2, 8), PALETTE.tech, 2, height(2, -38) + 10, -38);
  // Lake: water wheel and year posts.
  const wheel = add(new THREE.TorusGeometry(2.2, 0.35, 6, 14), PALETTE.wood, -10, 0.8, 26);
  wheel.rotation.y = Math.PI / 3;
  for (const x of [-4, 0, 4]) block([x, 44], [0.4, 1.4, 0.4], PALETTE.wood);

  const sown = plantForest();
  const forest: Tree[] = [...sown];
  for (const { at: [x, z], radius } of sown) {
    physics.createCollider(rapier.ColliderDesc.cylinder(1.5, radius).setTranslation(x, height(x, z) + 1.5, z));
  }
  forest.push(...buildMountain(scene));
  return forest;
}
