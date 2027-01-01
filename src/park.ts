// The calisthenics park: pull-up bars in an L, wooden rings, parallel bars and parallettes on a rubber pad.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/park.glb?url';
import { nightGlow, propMaterials } from './toon.ts';
import { height } from './world.ts';
import { BARS, PARK_AT, PARK_POSTS } from './park-data.ts';

export async function loadPark(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const { scene: library } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
  // These copies are the park's own, so they can catch the light of its two lanterns.
  for (const [name, strength] of [['rubber', 0.14], ['steel', 0.4], ['stone', 0.4], ['wood_light', 0.35]] as const) {
    nightGlow(materials[name] as THREE.MeshToonNodeMaterial, strength);
  }
  library.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.material = materials[(mesh.material as THREE.Material).name] ?? mesh.material;
    mesh.castShadow = mesh.receiveShadow = true;
  });
  const [x, z] = PARK_AT;
  const park = library.getObjectByName('Park')!.clone();
  park.position.set(x, height(x, z), z);
  scene.add(park);
  const ground = height(x, z);
  for (const [px, pz, tall] of PARK_POSTS) {
    physics.createCollider(rapier.ColliderDesc.cylinder(tall / 2, 0.08)
      .setTranslation(x + px, ground + tall / 2, z + pz));
  }
  // Each low bar is a thin wall down to the ground, tall enough that León cannot step over it.
  for (const [x1, z1, x2, z2, bar] of BARS) {
    const tall = Math.max(bar, 0.7);
    physics.createCollider(rapier.ColliderDesc
      .cuboid(Math.abs(x2 - x1) / 2 + 0.04, tall / 2, Math.abs(z2 - z1) / 2 + 0.04)
      .setTranslation(x + (x1 + x2) / 2, ground + tall / 2, z + (z1 + z2) / 2));
  }
}
