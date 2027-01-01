// Shared look: cel shading, León's outline, glowing tech and see-through foliage.
import * as THREE from 'three/webgpu';
import { bool, cameraPosition, clamp, dot, float, fract, length, materialColor, mix, normalLocal, normalWorld,
  positionLocal, positionWorld, screenCoordinate, sin, smoothstep, step, texture, time, uniform, vec2, vec3, vec4 } from 'three/tsl';
import type { Point } from './world.ts';

/** Direction the light comes from: the sun by day, the moon by night. Set by environment.ts. */
export const SUN = new THREE.Vector3(16, 15, 11).normalize();
/** 0 by day, 1 at night: lamps and the warm tint follow it. */
export const nightAmount = uniform(0);
/** Multiplier for unlit surfaces (León, signs), dimmer at night. */
export const tint = uniform(new THREE.Vector3(1, 1, 1));

// Light pools under the lamps, painted once: each lamp lights about 2 m around it.
const POOL = 192;
const POOL_EXTENT = 144; // metres covered, centred on the plaza
const pools = new THREE.DataTexture(new Uint8Array(POOL * POOL * 4), POOL, POOL, THREE.RGBAFormat);
pools.magFilter = pools.minFilter = THREE.LinearFilter;
const LAMP_COLOR = vec3(1, 0.72, 0.4);

export function paintLamps(lamps: readonly Point[]) {
  const data = pools.image.data as Uint8Array;
  for (let j = 0; j < POOL; j++) {
    for (let i = 0; i < POOL; i++) {
      const x = ((i + 0.5) / POOL) * POOL_EXTENT - POOL_EXTENT / 2;
      const z = ((j + 0.5) / POOL) * POOL_EXTENT - POOL_EXTENT / 2;
      let light = 0;
      for (const [lx, lz] of lamps) light = Math.max(light, Math.exp(-((x - lx) ** 2 + (z - lz) ** 2) / 7));
      const k = (j * POOL + i) * 4;
      data[k] = data[k + 1] = data[k + 2] = Math.round(light * 255);
      data[k + 3] = 255;
    }
  }
  pools.needsUpdate = true;
}

const lampLight = () => texture(pools, positionWorld.xz.add(POOL_EXTENT / 2).div(POOL_EXTENT)).r;

/** Makes a surface glow with the lamps' light at night; dark surfaces want less strength. */
export function nightGlow<T extends THREE.MeshToonNodeMaterial>(material: T, strength = 0.4) {
  material.emissiveNode = LAMP_COLOR.mul(lampLight().mul(nightAmount).mul(strength));
  return material;
}

/** A signboard or screen drawn with a texture: unlit, so it follows the tint. */
export function litMap(map: THREE.Texture) {
  return new THREE.MeshBasicNodeMaterial({ colorNode: vec4(texture(map).xyz.mul(tint), 1) });
}

/** Lantern glass: dim by day, bright at night. */
export function warmGlass() {
  return new THREE.MeshBasicNodeMaterial({ colorNode: vec3(1, 0.8, 0.5).mul(mix(float(0.6), float(1.8), nightAmount)) });
}
/** León's chest; foliage between it and the camera dissolves. */
export const focus = uniform(new THREE.Vector3());

const ramp = new THREE.DataTexture(new Uint8Array([120, 185, 255, 255]), 4, 1, THREE.RedFormat);
ramp.needsUpdate = true;

export const toon = (color: number, extra: THREE.MeshToonNodeMaterialParameters = {}) =>
  new THREE.MeshToonNodeMaterial({ color, gradientMap: ramp, ...extra });

const flat = (color: number) => new THREE.MeshBasicNodeMaterial({ color });

/** Dithers away whatever stands between the camera and León. */
export function seeThrough<T extends THREE.NodeMaterial>(material: T) {
  const sight = focus.sub(cameraPosition);
  const along = clamp(dot(positionWorld.sub(cameraPosition), sight).div(dot(sight, sight)), 0, 1);
  const away = length(positionWorld.sub(cameraPosition.add(sight.mul(along))));
  const hide = smoothstep(1.7, 1.35, away).mul(step(along, 0.97))
    .mul(step(focus.y.sub(0.55), positionWorld.y)); // ground-level things never cover him
  const noise = fract(sin(dot(screenCoordinate.xy, vec2(12.9898, 78.233))).mul(43758.5453));
  material.maskNode = noise.greaterThanEqual(hide);
  material.maskShadowNode = bool(true); // the shadow stays
  return material;
}


export function waterMaterial() {
  const material = toon(0x4f9bb0);
  const ripple = sin(positionWorld.x.mul(2.1).add(time.mul(1.3)))
    .mul(sin(positionWorld.z.mul(1.7).sub(time.mul(0.9))));
  material.colorNode = mix(materialColor, vec3(0.62, 0.86, 0.86), smoothstep(0.72, 0.9, ripple));
  return material;
}

function glowingCable() {
  const material = toon(0x2f4a44);
  const pulse = smoothstep(0.85, 1, sin(positionWorld.y.mul(4).add(positionWorld.x).sub(time.mul(3))));
  material.emissiveNode = vec3(0.23, 0.69, 0.62).mul(pulse.mul(0.45));
  return material;
}

/** Material for each name used by tools/build_plaza.py. */
export function propMaterials(): Record<string, THREE.Material> {
  const solid = {
    bark: toon(0x6e4a32), wood: toon(0xa77b52), wood_light: toon(0xc59a68),
    stone: toon(0xa9b2a3), stone_dark: toon(0x7f897d), metal: toon(0x6d7675), steel: toon(0xb4bcbc),
    roof: toon(0x9a4f35), roof_dark: toon(0x7d3d2c), cream: toon(0xe8dcc0), moss: toon(0x78945b),
    leaf: toon(0x4f7544), leaf_dark: toon(0x344f38), leaf_light: toon(0x8aa857),
    rubber: toon(0x2b2f33), brick: toon(0xb5452f), coal: toon(0x2f3033), chalk: toon(0xe6e2d8),
    soil: toon(0x9b7a55), earth: toon(0x4a3526), mud: toon(0x7a5a3a), rockwall: toon(0x77716a), flower: toon(0xf2b65a), screen: toon(0x223250), brass: toon(0xd9a441), shroom: flat(0xe7b0cf), cable: glowingCable(), glow: flat(0x9af0e2), warm: warmGlass(),
  };
  Object.values(solid).forEach(seeThrough);
  return { ...solid, water: waterMaterial() };
}

/** León's Blender shader: flat colour, one hard shadow step and a soft highlight. */
function cel(source: THREE.MeshStandardMaterial) {
  const material = new THREE.MeshBasicNodeMaterial({ color: source.color, map: source.map });
  const lit = dot(normalWorld.normalize(), uniform(SUN)).add(0.12);
  const shade = mix(vec3(0.55, 0.46, 0.44), vec3(1), smoothstep(0, 0.035, lit));
  material.colorNode = materialColor.mul(mix(shade, vec3(1.1, 1.08, 1.06), smoothstep(0.9, 0.93, lit)))
    .mul(tint).add(materialColor.mul(LAMP_COLOR).mul(lampLight().mul(nightAmount).mul(0.3)));
  return material;
}

/** Cel shading plus an inverted-hull outline that follows bones and shape keys. */
export function styleCharacter(model: THREE.Object3D, outlineWidth: number) {
  const meshes: THREE.SkinnedMesh[] = [];
  model.traverse((object) => { if ((object as THREE.SkinnedMesh).isSkinnedMesh) meshes.push(object as THREE.SkinnedMesh); });
  model.updateWorldMatrix(true, true);
  const scale = new THREE.Vector3();
  for (const mesh of meshes) {
    mesh.material = cel(mesh.material as THREE.MeshStandardMaterial);
    mesh.castShadow = true;
    mesh.frustumCulled = false;
    const material = new THREE.MeshBasicNodeMaterial({ color: 0x1c0f0a, side: THREE.BackSide });
    const width = float(outlineWidth / mesh.getWorldScale(scale).x);
    material.positionNode = positionLocal.add(normalLocal.normalize().mul(width));
    const outline = new THREE.SkinnedMesh(mesh.geometry, material);
    outline.bind(mesh.skeleton, mesh.bindMatrix);
    outline.morphTargetInfluences = mesh.morphTargetInfluences;
    outline.morphTargetDictionary = mesh.morphTargetDictionary;
    outline.position.copy(mesh.position);
    outline.quaternion.copy(mesh.quaternion);
    outline.scale.copy(mesh.scale);
    outline.frustumCulled = false;
    mesh.parent!.add(outline);
  }
}
