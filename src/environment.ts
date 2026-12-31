// Warm late afternoon: sky, sun and fireflies.
import * as THREE from 'three/webgpu';
import { mix, screenUV, smoothstep, vec3 } from 'three/tsl';
import { SUN } from './toon.ts';

const SHADOW_HALF = 24;

export function createEnvironment(scene: THREE.Scene, shadowSize: number) {
  const texel = (SHADOW_HALF * 2) / shadowSize;
  scene.backgroundNode = mix(vec3(0.36, 0.52, 0.66), vec3(0.93, 0.66, 0.38), smoothstep(0, 0.45, screenUV.y));
  scene.fog = new THREE.Fog(0xf0cfa0, 38, 105);
  scene.add(new THREE.HemisphereLight(0xe4ecf2, 0x6b7a4a, 1.9));
  const sun = new THREE.DirectionalLight(0xffc57d, 2.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(shadowSize, shadowSize);
  sun.shadow.normalBias = 0.04;
  Object.assign(sun.shadow.camera, { left: -SHADOW_HALF, right: SHADOW_HALF, top: SHADOW_HALF, bottom: -SHADOW_HALF });
  scene.add(sun, sun.target);

  const fireflies = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.03),
    new THREE.MeshBasicNodeMaterial({ color: 0xfff0a8 }), 45);
  fireflies.frustumCulled = false;
  scene.add(fireflies);
  const matrix = new THREE.Matrix4();
  let elapsed = 0;

  return {
    update(delta: number, at: { x: number; y: number; z: number }) {
      elapsed += delta;
      // Moving in whole texels keeps shadow edges from shimmering.
      const x = Math.round(at.x / texel) * texel;
      const z = Math.round(at.z / texel) * texel;
      sun.target.position.set(x, 0, z);
      sun.position.copy(sun.target.position).addScaledVector(SUN, 40);
      for (let i = 0; i < fireflies.count; i++) {
        const a = i * 2.39996;
        const r = 2 + ((i * 7) % 13);
        fireflies.setMatrixAt(i, matrix.makeTranslation(
          Math.cos(a) * r + Math.sin(elapsed * 0.4 + i) * 0.8,
          0.6 + ((i * 3) % 7) * 0.28 + Math.sin(elapsed * 0.9 + i * 2) * 0.2,
          Math.sin(a) * r + Math.cos(elapsed * 0.3 + i) * 0.8,
        ));
      }
      fireflies.instanceMatrix.needsUpdate = true;
    },
  };
}
