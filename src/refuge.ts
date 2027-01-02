// The refuge: the house in the tree, the campfire and the milestones of the path.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/refuge.glb?url';
import { propMaterials } from './toon.ts';
import { height, type Point } from './world.ts';
import { CAMPFIRE_AT, HOUSE_AT, HOUSE_TURN, MILESTONES } from './refuge-data.ts';

export async function loadRefuge(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const { scene: library } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
  library.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.material = materials[(mesh.material as THREE.Material).name] ?? mesh.material;
    mesh.castShadow = mesh.receiveShadow = true;
  });
  const place = (name: string, [x, z]: Point, turn: number) => {
    const copy = library.getObjectByName(name)!.clone();
    copy.position.set(x, height(x, z), z);
    copy.rotation.y = turn;
    scene.add(copy);
    return copy;
  };

  place('House', HOUSE_AT, HOUSE_TURN);
  const campfire = place('Campfire', CAMPFIRE_AT, 0);
  // Each milestone faces the walker coming from the plaza.
  for (const at of MILESTONES) place('Milestone', at, -Math.PI / 2);

  // Solid parts, in each model's own x/z.
  const turned = (at: Point, turn: number, x: number, z: number) => [
    at[0] + x * Math.cos(turn) + z * Math.sin(turn), height(...at), at[1] - x * Math.sin(turn) + z * Math.cos(turn)] as const;
  const circle = (at: Point, turn: number, x: number, z: number, radius: number) => {
    const [px, py, pz] = turned(at, turn, x, z);
    physics.createCollider(rapier.ColliderDesc.cylinder(1, radius).setTranslation(px, py + 1, pz));
  };
  const box = (at: Point, turn: number, x0: number, x1: number, z0: number, z1: number) => {
    const [px, py, pz] = turned(at, turn, (x0 + x1) / 2, (z0 + z1) / 2);
    physics.createCollider(rapier.ColliderDesc.cuboid((x1 - x0) / 2, 1, (z1 - z0) / 2).setTranslation(px, py + 1, pz)
      .setRotation({ x: 0, y: Math.sin(turn / 2), z: 0, w: Math.cos(turn / 2) }));
  };
  circle(HOUSE_AT, HOUSE_TURN, -0.5, -0.5, 2.05);
  box(HOUSE_AT, HOUSE_TURN, -2.25, 1.25, -2.45, -0.8);
  box(HOUSE_AT, HOUSE_TURN, -2.97, -2.25, -1.6, 1.3);
  box(HOUSE_AT, HOUSE_TURN, 1.2, 1.95, -1.95, 1.05);
  box(HOUSE_AT, HOUSE_TURN, -1.8, -1.15, 1.5, 2.12);
  box(HOUSE_AT, HOUSE_TURN, 0.05, 0.83, 1.78, 2.22);
  circle(CAMPFIRE_AT, 0, 0, 0, 0.85);
  box(CAMPFIRE_AT, 0, -0.57, 0.57, -1.72, -1.28);
  box(CAMPFIRE_AT, 0, -1.77, -1.23, -0.45, 0.71);
  box(CAMPFIRE_AT, 0, 1.23, 1.77, -0.45, 0.71);
  for (const at of MILESTONES) circle(at, 0, 0, 0, 0.2);

  // The flame is its own light: unlit, so neither noon nor night dulls it.
  const fire = new THREE.MeshBasicNodeMaterial({ color: 0xffa63a });
  campfire.getObjectByName('Beat_Flame')?.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (mesh.isMesh) mesh.material = fire;
  });

  // It lights the logs, the ground around and whoever comes close.
  const glow = new THREE.PointLight(0xff8a3a, 10, 9);
  glow.position.set(CAMPFIRE_AT[0], height(...CAMPFIRE_AT) + 0.9, CAMPFIRE_AT[1]);
  scene.add(glow);

  const flame = campfire.getObjectByName('Beat_Flame');
  const rest = flame?.scale.clone();
  let elapsed = 0;
  return (delta: number) => {
    elapsed += delta;
    const flicker = Math.sin(elapsed * 9) * 0.06 + Math.sin(elapsed * 23) * 0.04;
    if (flame && rest) flame.scale.copy(rest).multiplyScalar(1 + flicker);
    glow.intensity = 10 * (1 + flicker * 1.6);
  };
}
