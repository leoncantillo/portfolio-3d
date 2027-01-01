// What grows and flows on the cave's mountain: the stream, mud stones, bushes and trees.
import * as THREE from 'three/webgpu';
import { attribute, float, materialColor, mix, sin, smoothstep, time, vec3 } from 'three/tsl';
import { toon } from './toon.ts';
import { toLocal } from './cave-data.ts';
import { PEAK, STREAM_SAMPLES, massif, nearestSample } from './mountain.ts';
import { STREAM_RIBBON } from './stream-ribbon.ts';
import { height } from './world.ts';
import type { Tree } from './plaza.ts';

/** A ribbon that follows the water's surface; it foams where it falls. */
function stream() {
  const position: number[] = [];
  const along: number[] = [];
  const foam: number[] = [];
  const index: number[] = [];
  STREAM_RIBBON.forEach(({ points, along: length, steep }, i) => {
    for (const point of points) {
      position.push(...point);
      along.push(length);
      foam.push(steep);
    }
    if (i > 0) {
      for (const a of [(i - 1) * 3, (i - 1) * 3 + 1]) index.push(a, a + 3, a + 1, a + 1, a + 3, a + 4);
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('along', new THREE.Float32BufferAttribute(along, 1));
  geometry.setAttribute('foam', new THREE.Float32BufferAttribute(foam, 1));
  geometry.setIndex(index);
  geometry.computeVertexNormals();

  const material = toon(0x4f9bb0, { side: THREE.DoubleSide });
  const flow = attribute<'float'>('along', 'float').mul(3).sub(time.mul(5));
  const fall = attribute<'float'>('foam', 'float');
  const ripple = smoothstep(float(0.75), float(0.95), sin(flow).mul(0.5).add(sin(flow.mul(2.3)).mul(0.5)));
  material.colorNode = mix(materialColor, vec3(0.86, 0.95, 0.95), ripple.mul(0.5).add(fall.mul(0.7)).min(1));
  return new THREE.Mesh(geometry, material);
}

// Deterministic, so the slope is the same on every load.
let seed = 23;
const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

/** Random spots on the slope, clear of the stream and the facade. */
function spots(count: number, clear: number, apart: number) {
  const found: [number, number][] = [];
  for (let tries = 0; found.length < count && tries < count * 60; tries++) {
    const angle = random() * Math.PI * 2;
    const radius = 2 + random() * 19;
    const x = PEAK[0] + Math.cos(angle) * radius;
    const z = PEAK[1] + Math.sin(angle) * radius;
    const [lx, lz] = toLocal(x, z);
    if (massif(x, z) < 0.6 || nearestSample(x, z).distance < clear || (Math.abs(lx) < 8 && lz > -5)) continue;
    if (found.some(([fx, fz]) => Math.hypot(x - fx, z - fz) < apart)) continue;
    found.push([x, z]);
  }
  return found;
}

function scatter(scene: THREE.Scene, detail: number, color: number, places: [number, number][],
  size: [number, number], squash: number) {
  const mesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, detail), toon(color), places.length);
  const dummy = new THREE.Object3D();
  places.forEach(([x, z], i) => {
    const scale = size[0] + random() * (size[1] - size[0]);
    dummy.position.set(x, height(x, z) + scale * squash * 0.35, z);
    dummy.rotation.set(random() * 0.4, random() * 6.28, random() * 0.4);
    dummy.scale.set(scale, scale * squash, scale * (0.7 + random() * 0.6));
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
  });
  mesh.castShadow = mesh.receiveShadow = true;
  scene.add(mesh);
}

/** Adds the stream and the slope's plants; returns the trees for the forest to draw. */
export function buildMountain(scene: THREE.Scene): Tree[] {
  scene.add(stream());
  const trees = spots(55, 2.6, 2.4).map((at): Tree =>
    ({ at, scale: 0.6 + random() * 0.45, turn: random() * 6.28, kind: Math.floor(random() * 3) }));
  scatter(scene, 0, 0x6b4f35, spots(45, 1.6, 1.5), [0.25, 0.8], 0.6);
  scatter(scene, 0, 0x8a6c4a, spots(30, 1.4, 1.5), [0.2, 0.55], 0.7);
  scatter(scene, 1, 0x4f7544, spots(70, 1.5, 1.2), [0.35, 0.75], 0.75);
  scatter(scene, 1, 0x78945b, spots(40, 1.3, 1.2), [0.25, 0.5], 0.7);
  // Muddy stones along the water's edges.
  const banks = STREAM_SAMPLES.filter((_, i) => i % 3 === 0).flatMap(({ x, z }, i): [number, number][] =>
    [[x + (i % 2 ? 1.3 : -1.3), z + (random() - 0.5)]]);
  scatter(scene, 0, 0x5e4732, banks, [0.2, 0.55], 0.65);
  return trees;
}
