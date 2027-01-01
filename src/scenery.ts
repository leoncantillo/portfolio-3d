import * as THREE from 'three/webgpu';
import { color, materialColor, mix, mx_noise_float, normalWorld, positionWorld, smoothstep, vec3 } from 'three/tsl';
import type RAPIER from '@dimforge/rapier3d-compat';
import { BRIDGE, FOOTBRIDGE, TRAIL_BRIDGE, PATHS, RIVER, RIVER_HALF_WIDTH, WATER_LEVEL, WORLD_RADIUS,
  GROUND_CELLS, GROUND_SIZE, ZONES, distanceToLine, height, shore, type Point } from './world.ts';
import { nightGlow, toon, waterMaterial } from './toon.ts';
import { massif, nearestSample, noise, trail } from './mountain.ts';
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
  const [grass, patch, path, rock, mud, earth, sand, moss] = [0x6f8a48, 0x7f9a50, 0xab8f68, 0x8a7a64, 0x7a5a3a, 0x563e2b, 0xd3bd8c, 0x546e38]
    .map((hex) => [(hex >> 16) & 255, (hex >> 8) & 255, hex & 255]);
  for (let j = 0; j < GROUND_PIXELS; j++) {
    for (let i = 0; i < GROUND_PIXELS; i++) {
      const x = -size / 2 + ((i + 0.5) * size) / GROUND_PIXELS;
      const z = size / 2 - ((j + 0.5) * size) / GROUND_PIXELS;
      const wobble = Math.sin(x * 2.3 + Math.sin(z * 1.7)) * 0.14 + Math.sin(z * 3.1 + x) * 0.08;
      const distance = Math.min(...PATHS.map((line) => distanceToLine(x, z, line))) + wobble;
      const onPath = Math.max(0, Math.min(1, (1.45 - distance) / 0.3));
      const meadow = Math.sin(x * 0.55) * Math.sin(z * 0.47) + Math.sin((x + z) * 0.31) > 0.45 ? patch : grass;
      const tall = massif(x, z);
      let base = z > shore(x) - 3 ? sand : meadow;
      if (tall > 1) {
        // Soil by slope, broken into patches: grass holds wherever it can, earth and stone show through.
        const slope = Math.hypot(massif(x + 0.4, z) - massif(x - 0.4, z), massif(x, z + 0.4) - massif(x, z - 0.4)) / 0.8;
        const patches = noise(x * 0.22, z * 0.22) * 0.7 + noise(x * 0.75, z * 0.75) * 0.35;
        const wet = x > -42 && x < -20 && z < -9 && nearestSample(x, z).distance < 2;
        const bare = slope + patches - (tall < 5 ? 0.4 : 0);
        base = wet ? earth : bare > 1.75 ? (patches > 0.3 ? rock : mud)
          : bare > 1.15 ? (patches > 0 ? mud : moss) : patches > 0.25 ? moss : meadow;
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
  // Steep faces are patched in world space (a texture seen from above would smear down them):
  // dark earth, with clods of mud, a few ledges of stone and moss where it can hold.
  const soil = nightGlow(toon(0xffffff, { map: groundTexture(size) }));
  const blot = (x: number, y: number, shift: number) => mx_noise_float(positionWorld.mul(vec3(x, y, x)).add(shift));
  const grain = blot(1.3, 1.6, 7).mul(0.18);
  let face = mix(color(0x5a402c), color(0x73543a), smoothstep(0.02, 0.1, blot(0.22, 0.5, 0).add(grain)));
  face = mix(face, color(0x857660), smoothstep(0.34, 0.4, blot(0.3, 0.75, 31).add(grain)));
  face = mix(face, color(0x526a34), smoothstep(0.12, 0.2, blot(0.26, 0.3, 63).add(grain)));
  const steep = smoothstep(0.66, 0.5, normalWorld.y).mul(smoothstep(0.8, 1.6, positionWorld.y));
  soil.colorNode = mix(materialColor, face, steep);
  const terrain = new THREE.Mesh(ground, soil);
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
  // The open sea, out past the fog.
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(440, 240).rotateX(-Math.PI / 2), water);
  sea.position.set(0, WATER_LEVEL - 0.005, 144);
  scene.add(sea);
  for (let i = 1; i < RIVER.length; i++) {
    for (let t = 0; t < 1; t += 0.08) {
      disc(RIVER[i - 1][0] + (RIVER[i][0] - RIVER[i - 1][0]) * t,
        RIVER[i - 1][1] + (RIVER[i][1] - RIVER[i - 1][1]) * t, RIVER_HALF_WIDTH);
    }
  }
  // The bridges are plain planks; the dock is modelled (dock.ts).
  for (const { at: [x, z], halfX, halfZ } of [BRIDGE, FOOTBRIDGE, TRAIL_BRIDGE]) {
    add(new THREE.BoxGeometry(halfX * 2, 0.3, halfZ * 2), PALETTE.wood, x, -0.12, z);
    physics.createCollider(rapier.ColliderDesc.cuboid(halfX, 0.15, halfZ).setTranslation(x, -0.12, z));
  }

  // Workshop: the shed and the stands' pedestals are in workshop.ts; their colliders here.
  for (const [x, z] of STANDS) {
    physics.createCollider(rapier.ColliderDesc.cuboid(0.55, 0.45, 0.55).setTranslation(x, height(x, z) + 0.45, z));
  }
  // The refuge: a cabin and a campfire, plain volumes until it is designed.
  block([35, -5], [4, 2.6, 3.4], PALETTE.wood);
  add(new THREE.ConeGeometry(3.4, 1.8, 4), 0x9a4f35, 35, height(35, -5) + 3.5, -5).rotation.y = Math.PI / 4;
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    add(new THREE.DodecahedronGeometry(0.22), PALETTE.stone, 30 + Math.cos(a) * 0.7, height(30, 3) + 0.1, 3 + Math.sin(a) * 0.7);
  }
  add(new THREE.ConeGeometry(0.35, 0.8, 5), 0xf2a23a, 30, height(30, 3) + 0.4, 3);
  physics.createCollider(rapier.ColliderDesc.cylinder(0.5, 0.9).setTranslation(30, height(30, 3) + 0.5, 3));
  // Milestones of the journey along the way there.
  for (const [x, z] of [[18, -1], [22, -1.7], [26, -2.3]]) block([x, z], [0.4, 1.1, 0.4], PALETTE.wood);
  // The water wheel on the river's bank.
  const wheel = add(new THREE.TorusGeometry(1.6, 0.28, 6, 14), PALETTE.wood, -13, 0.6, 17);
  wheel.rotation.y = Math.PI / 3;

  const sown = plantForest();
  const forest: Tree[] = [...sown];
  for (const { at: [x, z], radius } of sown) {
    physics.createCollider(rapier.ColliderDesc.cylinder(1.5, radius).setTranslation(x, height(x, z) + 1.5, z));
  }
  const wild = buildMountain(scene);
  forest.push(...wild);
  // Only the trunks someone can reach need to be solid.
  for (const { at: [x, z], kind } of wild) {
    if (kind < 3 && trail(x, z)[0] < 7) physics.createCollider(rapier.ColliderDesc.cylinder(1.5, 0.3).setTranslation(x, height(x, z) + 1.5, z));
  }
  return forest;
}
