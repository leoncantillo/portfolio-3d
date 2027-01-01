// The workshop building and the figures that stand in front of the project screens.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/workshop.glb?url';
import { propMaterials } from './toon.ts';
import { height } from './world.ts';
import { STANDS } from './layout.ts';

/** Where the shed stands; its footprint is about 6.4 × 6.4 m. */
export const SHED = { at: [0, -40] as const, half: 3.2 };

export interface Workshop {
  /** A fresh copy of the figure for a project slug, or null if it has none. */
  figure(slug: string): THREE.Object3D | null;
}

export async function loadWorkshop(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER): Promise<Workshop> {
  const { scene: library } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
  library.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.material = materials[(mesh.material as THREE.Material).name] ?? mesh.material;
    mesh.castShadow = mesh.receiveShadow = true;
  });

  const [x, z] = SHED.at;
  const shed = library.getObjectByName('Workshop')!.clone();
  shed.position.set(x, height(x, z), z);
  // Its open side faces the plaza, like the stands.
  shed.rotation.y = Math.atan2(-x, -z) + Math.PI;
  scene.add(shed);
  physics.createCollider(rapier.ColliderDesc.cuboid(SHED.half, 2, SHED.half)
    .setTranslation(x, height(x, z) + 2, z));

  const pedestal = library.getObjectByName('Pedestal');
  for (const [px, pz] of STANDS) {
    const copy = pedestal?.clone();
    if (!copy) continue;
    copy.position.set(px, height(px, pz), pz);
    copy.rotation.y = Math.atan2(-px, -pz);
    scene.add(copy);
  }

  return {
    figure(slug) {
      const found = library.getObjectByName(`Figure_${slug}`) ?? library.getObjectByName('Figure_default');
      return found ? found.clone() : null;
    },
  };
}
