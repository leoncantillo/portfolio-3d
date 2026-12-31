import * as THREE from 'three/webgpu';
import { attribute, cos, float, materialColor, mix, positionGeometry, sin, smoothstep, texture, time, vec3 } from 'three/tsl';
import { nightGlow, toon } from './toon.ts';
import { TRAIL, createTrail } from './trail.ts';
import { PATHS, distanceToLine, height, isBlocked } from './world.ts';
import { PLAZA } from './layout.ts';

const RADIUS = 19;
const BLADE = 0.3;

/** A tuft of three blades, both faces, lit from above so it reads like the ground. */
function tuft() {
  const position: number[] = [];
  for (let i = 0; i < 3; i++) {
    const a = (i * Math.PI * 2) / 3;
    const [x, z] = [Math.cos(a) * 0.09, Math.sin(a) * 0.09];
    const [sx, sz] = [-Math.sin(a) * 0.035, Math.cos(a) * 0.035];
    const left = [x - sx, 0, z - sz];
    const right = [x + sx, 0, z + sz];
    const tip = [x * 1.9, BLADE, z * 1.9];
    position.push(...left, ...right, ...tip, ...right, ...left, ...tip);
  }
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(position.map((_, i): number => (i % 3 === 1 ? 1 : 0)), 3));
  return geometry;
}

export function createGrass(scene: THREE.Scene) {
  let seed = 11;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const offsets: number[] = [];
  const step = 0.27;
  for (let gx = -RADIUS; gx <= RADIUS; gx += step) {
    for (let gz = -RADIUS; gz <= RADIUS; gz += step) {
      const x = gx + (random() - 0.5) * step;
      const z = gz + (random() - 0.5) * step;
      const clear = Math.hypot(x, z) < RADIUS - random() * 3 && !isBlocked(x, z)
        && PATHS.every((path) => distanceToLine(x, z, path) > 1.15 + random() * 0.5)
        && PLAZA.every(({ at, solid }) => !solid || Math.hypot(x - at[0], z - at[1]) > solid * 0.9);
      if (clear) offsets.push(x, height(x, z), z, random());
    }
  }
  const geometry = tuft();
  geometry.setAttribute('offset', new THREE.InstancedBufferAttribute(new Float32Array(offsets), 4));
  geometry.instanceCount = offsets.length / 4;

  const trail = createTrail();
  const map = new THREE.DataTexture(trail.data, TRAIL.size, TRAIL.size, THREE.RedFormat);
  map.magFilter = map.minFilter = THREE.LinearFilter;
  map.needsUpdate = true;

  const offset = attribute<'vec4'>('offset', 'vec4');
  const pressed = texture(map, offset.xz.div(TRAIL.extent).add(0.5)).level(float(0)).r;
  const angle = offset.w.mul(6.283);
  const local = positionGeometry;
  const grow = offset.w.mul(0.7).add(0.65);
  const sway = sin(time.mul(1.8).add(offset.x.mul(0.6)).add(offset.z.mul(0.45))).mul(0.09)
    .mul(local.y.div(BLADE));

  const material = nightGlow(toon(0xffffff));
  material.positionNode = vec3(
    local.x.mul(cos(angle)).sub(local.z.mul(sin(angle))).add(sway).add(pressed.mul(local.y).mul(cos(angle)).mul(0.9)),
    local.y.mul(grow).mul(pressed.mul(-0.85).add(1)),
    local.x.mul(sin(angle)).add(local.z.mul(cos(angle))).add(pressed.mul(local.y).mul(sin(angle)).mul(0.9)),
  ).add(offset.xyz);
  const base = mix(vec3(0.165, 0.27, 0.09), vec3(0.42, 0.5, 0.16), smoothstep(0, BLADE, local.y));
  material.colorNode = materialColor.mul(mix(base, vec3(0.55, 0.56, 0.24), pressed.mul(0.75)));

  const grass = new THREE.Mesh(geometry, material);
  grass.frustumCulled = false;
  grass.receiveShadow = true;
  scene.add(grass);

  return {
    update(delta: number, x: number, z: number) {
      trail.fade(delta);
      trail.stamp(x, z, 0.75);
      map.needsUpdate = true;
    },
  };
}
