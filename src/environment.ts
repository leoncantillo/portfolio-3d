// Sky, sun or moon, fog and fireflies, following the time of day.
import * as THREE from 'three/webgpu';
import { fog, max, mix, positionWorld, rangeFogFactor, reference, screenUV, smoothstep, uniform, vec3 } from 'three/tsl';
import { lightAt } from './daylight.ts';
import { SUN, nightAmount, paintLamps, tint } from './toon.ts';
import type { Point } from './world.ts';

const SHADOW_HALF = 24;
/** The light changes in steps this many seconds apart: small enough to look continuous. */
const REFRESH = 20;

/** The entrance circle: only what is within radius of center shows; veil darkens the sky with it. */
export type Reveal = ReturnType<typeof createEnvironment>['reveal'];

export function createEnvironment(scene: THREE.Scene, shadowSize: number, lamps: readonly Point[]) {
  const texel = (SHADOW_HALF * 2) / shadowSize;
  const top = uniform(new THREE.Color());
  const bottom = uniform(new THREE.Color());
  const reveal = { center: uniform(new THREE.Vector2()), radius: uniform(10_000), veil: uniform(0) };
  const dark = vec3(0.005, 0.009, 0.006);
  scene.backgroundNode = mix(mix(top, bottom, smoothstep(0, 0.45, screenUV.y)), dark, reveal.veil);
  scene.fog = new THREE.Fog(0xf0cfa0, 38, 105);
  // The distance haze and the entrance circle share one node, so no material is rebuilt afterwards.
  const away = positionWorld.xz.sub(reveal.center).length();
  // Multiplied by veil, so whatever the circle has not reached yet fades in with the sky.
  const hidden = smoothstep(reveal.radius.sub(0.35), reveal.radius, away).mul(reveal.veil);
  const ring = smoothstep(reveal.radius.sub(0.55), reveal.radius.sub(0.35), away)
    .mul(smoothstep(reveal.radius.sub(0.35), reveal.radius, away).oneMinus()).mul(reveal.veil);
  const haze = rangeFogFactor(reference('near', 'float', scene.fog), reference('far', 'float', scene.fog));
  scene.fogNode = fog(mix(mix(reference('color', 'color', scene.fog), dark, hidden), vec3(0.23, 0.69, 0.62), ring),
    max(max(haze, hidden), ring));
  const hemisphere = new THREE.HemisphereLight(0xe4ecf2, 0x6b7a4a, 1.9);
  scene.add(hemisphere);
  const sun = new THREE.DirectionalLight(0xffc57d, 2.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(shadowSize, shadowSize);
  sun.shadow.normalBias = 0.04;
  Object.assign(sun.shadow.camera, { left: -SHADOW_HALF, right: SHADOW_HALF, top: SHADOW_HALF, bottom: -SHADOW_HALF });
  scene.add(sun, sun.target);
  paintLamps(lamps);

  const fireflies = new THREE.InstancedMesh(new THREE.OctahedronGeometry(0.03),
    new THREE.MeshBasicNodeMaterial({ color: 0xfff0a8 }), 45);
  fireflies.frustumCulled = false;
  fireflies.visible = false;
  scene.add(fireflies);
  const matrix = new THREE.Matrix4();
  let elapsed = 0;
  let refreshedAt = -Infinity;

  const apply = (hour: number) => {
    const light = lightAt(hour);
    SUN.set(...light.dir);
    sun.color.set(light.color);
    sun.intensity = light.intensity;
    hemisphere.color.set(light.sky.sky);
    hemisphere.groundColor.set(light.sky.ground);
    hemisphere.intensity = light.sky.skyIntensity;
    scene.fog!.color.set(light.sky.fog);
    top.value.set(light.sky.top);
    bottom.value.set(light.sky.bottom);
    nightAmount.value = light.sky.night;
    tint.value.set(1 - 0.45 * light.sky.night, 1 - 0.35 * light.sky.night, 1 - 0.1 * light.sky.night);
    fireflies.visible = light.sky.night > 0.05;
  };

  return {
    reveal,
    update(delta: number, at: { x: number; y: number; z: number }, hour: number) {
      elapsed += delta;
      if (elapsed - refreshedAt >= REFRESH) { refreshedAt = elapsed; apply(hour); }
      // Moving in whole texels keeps shadow edges from shimmering.
      const x = Math.round(at.x / texel) * texel;
      const z = Math.round(at.z / texel) * texel;
      sun.target.position.set(x, at.y, z);
      sun.position.copy(sun.target.position).addScaledVector(SUN, 40);
      if (!fireflies.visible) return;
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
