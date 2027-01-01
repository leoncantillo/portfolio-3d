// What grows and flows on the cave's mountain: the stream, mud stones, bushes and trees.
import * as THREE from 'three/webgpu';
import { attribute, float, materialColor, mix, sin, smoothstep, time, vec3 } from 'three/tsl';
import { toon } from './toon.ts';
import { toLocal } from './cave-data.ts';
import { STREAM_SAMPLES, massif, nearestSample, streamHalfWidth, trail } from './mountain.ts';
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

/** Random spots over the mountain and beside its trails, thickest at the foot. */
function spots(count: number, apart: number, edge = 3.4) {
  const found: [number, number][] = [];
  for (let tries = 0; found.length < count && tries < count * 40; tries++) {
    const x = -72 + random() * 72;
    const z = -74 + random() * 70;
    const tall = massif(x, z);
    const [away] = trail(x, z);
    if (tall < 0.2 && (away > 10 || x > -12)) continue;
    // Thick low down, sparse towards the peak.
    if (random() > (tall < 8 ? 1 : tall < 16 ? 0.7 : 0.5)) continue;
    const [lx, lz] = toLocal(x, z);
    if (away < edge || (Math.abs(lx) < 8 && lz > -5 && lz < 13) || Math.hypot(x, z + 33) < 12) continue;
    if (x > -44 && x < -20 && nearestSample(x, z).distance < 2.1) continue;
    if (found.some(([fx, fz]) => Math.hypot(x - fx, z - fz) < apart)) continue;
    found.push([x, z]);
  }
  return found;
}

function scatter(scene: THREE.Scene, geometry: THREE.BufferGeometry, color: number, places: [number, number][],
  size: [number, number], squash: number) {
  const mesh = new THREE.InstancedMesh(geometry, toon(color), places.length);
  const dummy = new THREE.Object3D();
  places.forEach(([x, z], i) => {
    const scale = size[0] + random() * (size[1] - size[0]);
    dummy.position.set(x, height(x, z) + scale * squash * 0.35, z);
    dummy.rotation.set(random() * 0.3, random() * 6.28, random() * 0.3);
    dummy.scale.set(scale, scale * squash, scale * (0.7 + random() * 0.6));
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
  });
  mesh.castShadow = mesh.receiveShadow = true;
  scene.add(mesh);
}

/** Adds the stream and the ground cover; returns trees and bushes for the forest to draw. */
export function buildMountain(scene: THREE.Scene): Tree[] {
  scene.add(stream());
  const grow = (places: [number, number][], kind: () => number, size: [number, number]) =>
    places.map((at): Tree => ({ at, scale: size[0] + random() * (size[1] - size[0]), turn: random() * 6.28, kind: kind() }));
  const plants = [
    ...grow(spots(330, 2.1), () => (random() < 0.5 ? 0 : random() < 0.6 ? 1 : 2), [0.55, 1.15]),
    ...grow(spots(620, 1.1, 3), () => 3, [0.5, 1.3]),
  ];
  const stone = new THREE.IcosahedronGeometry(1, 0);
  scatter(scene, stone, 0x6b4f35, spots(80, 1.5), [0.25, 0.85], 0.6);
  scatter(scene, stone, 0x8a6c4a, spots(70, 1.2, 2.6), [0.15, 0.45], 0.7);
  // Ferns and tall grass, right up to the trail's edge.
  const fern = new THREE.ConeGeometry(0.5, 1, 5, 1, true);
  scatter(scene, fern, 0x78945b, spots(650, 0.6, 2.2), [0.25, 0.6], 0.8);
  scatter(scene, fern, 0x4f7544, spots(400, 0.7, 2.4), [0.3, 0.7], 1.1);
  // Muddy stones on both banks, and boulders where the water falls.
  const banks: [number, number][] = [];
  const boulders: [number, number][] = [];
  STREAM_SAMPLES.forEach(({ x, z, level }, i) => {
    const next = STREAM_SAMPLES[Math.min(i + 1, STREAM_SAMPLES.length - 1)];
    const length = Math.hypot(next.x - x, next.z - z) || 1;
    const [sx, sz] = [-(next.z - z) / length, (next.x - x) / length];
    const half = streamHalfWidth(i / (STREAM_SAMPLES.length - 1));
    // The trail's bridge keeps its planks clear.
    if (Math.abs(z + 19) < 2.4 && Math.abs(x + 36) < 4) return;
    for (const side of [1, -1]) {
      const out = (half + 0.15 + random() * 0.6) * side;
      if (i % 2 === 0) banks.push([x + sx * out, z + sz * out]);
      if (level - next.level > 0.35 && i % 2 === 0) boulders.push([next.x + sx * side * (half + 0.3), next.z + sz * side * (half + 0.3)]);
    }
  });
  scatter(scene, stone, 0x5e4732, banks, [0.2, 0.55], 0.65);
  scatter(scene, stone, 0x8b8478, boulders, [0.45, 0.95], 0.75);
  // Pines on the far hills, so the horizon is woodland.
  const far: [number, number][] = [];
  for (let tries = 0; far.length < 1100 && tries < 12000; tries++) {
    const x = -82 + random() * 164;
    const z = -82 + random() * 108;
    if (Math.hypot(x, z) < 49 || massif(x, z) < 2 || trail(x, z)[0] < 8) continue;
    far.push([x, z]);
  }
  const pine = new THREE.ConeGeometry(0.55, 1.9, 6);
  scatter(scene, pine, 0x3f5c3a, far.filter((_, i) => i % 2 === 0), [0.9, 1.7], 1.25);
  scatter(scene, pine, 0x56703a, far.filter((_, i) => i % 2 === 1), [0.8, 1.4], 1.2);
  return plants;
}
