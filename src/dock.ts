// The dock and its boat, from tools/build_dock.py. Contact happens at its end.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/dock.glb?url';
import { propMaterials } from './toon.ts';
import { DOCK, DOCK_END } from './world.ts';

/** Where the model's origin stands: the shore end of the walkway, at water datum 0. */
const ORIGIN = [DOCK.at[0], DOCK.at[1] - DOCK.halfZ] as const;

export async function loadDock(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const { scene: model } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
  model.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.material = materials[(mesh.material as THREE.Material).name] ?? mesh.material;
    mesh.castShadow = mesh.receiveShadow = true;
  });
  model.position.set(ORIGIN[0], 0, ORIGIN[1]);
  scene.add(model);
  for (const { at: [x, z], halfX, halfZ } of [DOCK, DOCK_END]) {
    physics.createCollider(rapier.ColliderDesc.cuboid(halfX, 0.15, halfZ).setTranslation(x, -0.12, z));
  }

  // Posts, mailbox, mast, bollard, barrel and crate on the platform: [x, z, radius] from the origin.
  for (const [x, z, radius] of [[-3, 13.62, 0.13], [3, 13.62, 0.13], [2.05, 14.15, 0.35], [2.85, 15, 0.22],
    [-2.8, 15.6, 0.22], [-2.72, 14.5, 0.32], [-2.7, 17.1, 0.4]]) {
    physics.createCollider(rapier.ColliderDesc.cylinder(0.8, radius).setTranslation(ORIGIN[0] + x, 0.8, ORIGIN[1] + z));
  }

  const boat = model.getObjectByName('Boat');
  const rest = boat?.position.y ?? 0;
  let elapsed = 0;
  return (delta: number) => {
    elapsed += delta;
    if (!boat) return;
    boat.position.y = rest + Math.sin(elapsed * 1.1) * 0.04;
    boat.rotation.z = Math.sin(elapsed * 0.8) * 0.03;
  };
}
