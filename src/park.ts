// The calisthenics park: a climbing cage, parallel bars, stretch hoops and a rubber pad.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/park.glb?url';
import { propMaterials } from './toon.ts';
import { height } from './world.ts';
import { PARK_AT, PARK_POSTS } from './park-data.ts';

export async function loadPark(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const { scene: library } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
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
  // Posts block the way; the rubber pad and the bars do not.
  for (const [px, pz] of PARK_POSTS) {
    physics.createCollider(rapier.ColliderDesc.cylinder(1.2, 0.08)
      .setTranslation(x + px, height(x, z) + 1.2, z + pz));
  }
}
