import * as THREE from 'three/webgpu';
import { attribute, cos, fract, positionGeometry, sin, time, vec3 } from 'three/tsl';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/plaza.glb?url';
import { t as translate, type Key } from './i18n.ts';
import { PLAZA, type Prop } from './layout.ts';
import { createMapBoard } from './mapboard.ts';
import { litMap, propMaterials, seeThrough, toon } from './toon.ts';
import { height, nearestPathPoint, type Point } from './world.ts';

export interface Tree { at: Point; scale: number; turn: number; kind: number }
const FOREST = ['Pine', 'Oak', 'Birch', 'Bush'];

/** A signpost board: big cream letters on dark wood, readable on a small screen. */
function sign(text: string) {
  const canvas = document.createElement('canvas');
  canvas.width = 840;
  canvas.height = 172;
  const context = canvas.getContext('2d')!;
  context.fillStyle = '#4a2f1a';
  context.fillRect(0, 0, 840, 172);
  context.strokeStyle = '#ffd34d';
  context.lineWidth = 10;
  context.strokeRect(9, 9, 822, 154);
  context.fillStyle = '#fff3d6';
  context.font = 'bold 94px system-ui, sans-serif';
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  context.fillText(text, 420, 92, 790);
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  return map;
}

/** What each way offers, top to bottom in the order to visit; arrows as seen arriving from the south. */
const WAYS: [Key, string, string][] = [
  ['sign.projects', '↑', '↓'], ['sign.skills', '←', '→'], ['sign.about', '→', '←'], ['sign.contact', '↓', '↑'],
];

/** Droplets arcing from the upper bowl into the basin, animated on the GPU. */
function fountainJets(scene: THREE.Scene) {
  const [x, z] = PLAZA.find((item) => item.model === 'Fountain')!.at;
  const drops: number[] = [];
  for (let stream = 0; stream < 9; stream++) {
    for (let i = 0; i < 9; i++) drops.push((stream / 9) * Math.PI * 2, i / 9);
  }
  const source = new THREE.OctahedronGeometry(0.035).scale(1, 2.2, 1);
  const geometry = new THREE.InstancedBufferGeometry();
  geometry.setAttribute('position', source.getAttribute('position'));
  geometry.setAttribute('normal', source.getAttribute('normal'));
  geometry.setAttribute('drop', new THREE.InstancedBufferAttribute(new Float32Array(drops), 2));
  geometry.instanceCount = drops.length / 2;
  const drop = attribute<'vec2'>('drop', 'vec2');
  const t = fract(time.mul(1.1).add(drop.y));
  const reach = t.mul(0.42).add(0.66);
  const material = new THREE.MeshBasicNodeMaterial({ color: 0xbfeaf0 });
  material.positionNode = positionGeometry.add(vec3(
    cos(drop.x).mul(reach).add(x),
    t.mul(t).mul(-1.3).add(t.mul(0.15)).add(1.56 + height(x, z)),
    sin(drop.x).mul(reach).add(z),
  ));
  const jets = new THREE.Mesh(geometry, material);
  jets.frustumCulled = false;
  scene.add(jets);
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

  for (const { model: name, at: [x, z], turn, scale = 1, solid } of PLAZA) {
    const y = height(x, z);
    for (const part of [model(name), model(`${name}Crown`)]) {
      if (!part) continue;
      const copy = part.clone();
      copy.position.set(x, y, z);
      // Unless told otherwise, a lantern holds its arm over the nearest path.
      if (name === 'Lantern' && turn === undefined) {
        const [px, pz] = nearestPathPoint(x, z);
        copy.rotation.y = Math.atan2(-(pz - z), px - x);
      } else {
        copy.rotation.y = turn ?? 0;
      }
      copy.scale.setScalar(scale);
      scene.add(copy);
    }
    if (solid) physics.createCollider(rapier.ColliderDesc.cylinder(1, solid).setTranslation(x, y + 1, z));
  }

  // Forest: one instanced mesh per tree kind and material.
  const place = new THREE.Object3D();
  FOREST.forEach((name, kind) => {
    const trees = forest.filter((tree) => tree.kind === kind);
    for (const part of [model(name)!, model(`${name}Crown`)]) {
      if (!part) continue;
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

  fountainJets(scene);
  createMapBoard(scene, physics, rapier, PLAZA.find((item) => item.model === 'MapBoard')!);

  // Moving parts.
  const spinner = (name: string, type: Prop['model'], y: number) => {
    const [x, z] = PLAZA.find((item) => item.model === type)!.at;
    const part = model(name)!.clone();
    part.position.set(x, height(x, z) + y, z);
    scene.add(part);
    return part;
  };
  // The gear marks the settings, so it crowns the kiosk; the fountain gives ideas.
  const kiosk = PLAZA.find((item) => item.model === 'Kiosk')!;
  const turbine = spinner('Turbine', 'Kiosk', 3.15);
  turbine.rotation.y = kiosk.turn ?? 0;
  const idea = model('Idea') ? spinner('Idea', 'Fountain', 2.35) : undefined;
  const ideaY = idea ? idea.position.y : 0;
  const anemometer = spinner('Anemometer', 'Signpost', 3.03);

  // The signpost's boards face whoever arrives.
  const post = PLAZA.find((item) => item.model === 'Signpost')!.at;
  WAYS.forEach(([key, front, back], i) => {
    const board = new THREE.Group();
    board.position.set(post[0], height(...post) + 2.4 - i * 0.48, post[1] + 0.12);
    const plank = new THREE.Mesh(new THREE.BoxGeometry(2.14, 0.45, 0.06), seeThrough(toon(0x4a2f1a)));
    plank.castShadow = true;
    board.add(plank);
    for (const [side, arrow] of [[1, front], [-1, back]] as const) {
      const word = translate(key).toUpperCase();
      const text = arrow === '→' ? `${word} ${arrow}` : `${arrow} ${word}`;
      const label = new THREE.Mesh(new THREE.PlaneGeometry(2.1, 0.43), seeThrough(litMap(sign(text))));
      label.position.z = side * 0.032;
      label.rotation.y = side > 0 ? 0 : Math.PI;
      board.add(label);
    }
    scene.add(board);
  });

  let elapsed = 0;
  return (delta: number) => {
    turbine.rotation.z -= delta * 0.9;
    anemometer.rotation.y += delta * 2.2;
    if (idea) {
      elapsed += delta;
      idea.rotation.y += delta * 0.8;
      idea.position.y = ideaY + Math.sin(elapsed * 2.2) * 0.07;
    }
  };
}
