import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/plaza.glb?url';
import { PLAZA } from './layout.ts';
import { propMaterials, toon } from './toon.ts';
import { ZONES, height, type Point } from './world.ts';

export interface Tree { at: Point; scale: number; turn: number; kind: number }
const FOREST = ['Pine', 'Oak', 'Birch'];

function sign(text: string) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 112;
  const context = canvas.getContext('2d')!;
  context.fillStyle = '#c59a68';
  context.fillRect(0, 0, 512, 112);
  context.fillStyle = '#3b2616';
  context.font = 'bold 64px system-ui, sans-serif';
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  context.fillText(text, 256, 60);
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  return map;
}

export async function loadPlaza(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER, forest: Tree[]) {
  const { scene: library } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
  library.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.material = materials[(mesh.material as THREE.Material).name] ?? mesh.material;
    mesh.castShadow = mesh.receiveShadow = true;
  });
  const model = (name: string) => library.getObjectByName(name);

  for (const { model: name, at: [x, z], turn = 0, scale = 1, solid } of PLAZA) {
    const y = height(x, z);
    for (const part of [model(name), model(`${name}Crown`)]) {
      if (!part) continue;
      const copy = part.clone();
      copy.position.set(x, y, z);
      // The lantern arm and the other props face the middle of the plaza.
      copy.rotation.y = name === 'Lantern' ? Math.atan2(z, -x) : turn;
      copy.scale.setScalar(scale);
      scene.add(copy);
    }
    if (solid) physics.createCollider(rapier.ColliderDesc.cylinder(1, solid).setTranslation(x, y + 1, z));
  }

  // Forest: one instanced mesh per tree kind and material.
  const place = new THREE.Object3D();
  FOREST.forEach((name, kind) => {
    const trees = forest.filter((tree) => tree.kind === kind);
    for (const part of [model(name)!, model(`${name}Crown`)!]) {
      part.updateMatrixWorld(true);
      part.traverse((object) => {
        const mesh = object as THREE.Mesh;
        if (!mesh.isMesh) return;
        const instances = new THREE.InstancedMesh(mesh.geometry, mesh.material, trees.length);
        trees.forEach(({ at: [x, z], scale, turn }, i) => {
          place.position.set(x, height(x, z), z);
          place.rotation.y = turn;
          place.scale.setScalar(scale);
          place.updateMatrix();
          instances.setMatrixAt(i, place.matrix.clone().multiply(mesh.matrixWorld));
        });
        instances.castShadow = instances.receiveShadow = true;
        instances.computeBoundingSphere();
        scene.add(instances);
      });
    }
  });

  // Signpost boards pointing at the other zones.
  const post = PLAZA.find((item) => item.model === 'Signpost')!.at;
  ZONES.filter((zone) => zone.id !== 'plaza').forEach(({ name, at }, i) => {
    const board = new THREE.Group();
    board.position.set(post[0], height(...post) + 2.35 - i * 0.3, post[1]);
    board.rotation.y = Math.atan2(-(at[1] - post[1]), at[0] - post[0]);
    const wood = toon(0xc59a68);
    const plank = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.25, 0.06), wood);
    plank.position.x = 0.62;
    plank.castShadow = true;
    board.add(plank);
    const map = sign(name.replace(/^(La|El) /, '').toUpperCase());
    for (const side of [1, -1]) {
      const label = new THREE.Mesh(new THREE.PlaneGeometry(1.05, 0.23), new THREE.MeshBasicNodeMaterial({ map }));
      label.position.set(0.62, 0, side * 0.032);
      label.rotation.y = side > 0 ? 0 : Math.PI;
      board.add(label);
    }
    scene.add(board);
  });
}
