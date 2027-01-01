// The cave: the model from tools/build_cave.py, its colliders, the notice and the monitors.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/cave.glb?url';
import { litMap, propMaterials } from './toon.ts';
import { carve, drawWood } from './wood.ts';
import { skillTitle, t } from './i18n.ts';
import { height } from './world.ts';
import { CAVE_AT, CAVE_SOLIDS, CAVE_TURN, MONITORS, toWorld } from './cave-data.ts';
import type { SkillGroup } from './skill-data.ts';

function canvasPlane(width: number, height: number, pixels: [number, number]) {
  const canvas = document.createElement('canvas');
  [canvas.width, canvas.height] = pixels;
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, height), litMap(texture));
  const context = canvas.getContext('2d')!;
  context.textAlign = 'center';
  context.textBaseline = 'middle';
  return { canvas, context, texture, mesh };
}

export async function loadCave(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER) {
  const { scene: model } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(modelUrl);
  const materials = propMaterials();
  model.traverse((object) => {
    const mesh = object as THREE.Mesh;
    if (!mesh.isMesh) return;
    mesh.material = materials[(mesh.material as THREE.Material).name] ?? mesh.material;
    mesh.castShadow = mesh.receiveShadow = true;
  });
  const ground = height(...CAVE_AT);
  model.position.set(CAVE_AT[0], ground, CAVE_AT[1]);
  model.rotation.y = CAVE_TURN;
  scene.add(model);

  const turn = { x: 0, y: Math.sin(CAVE_TURN / 2), z: 0, w: Math.cos(CAVE_TURN / 2) };
  for (const { x, z, halfX, halfZ, height: tall } of CAVE_SOLIDS) {
    const [wx, wz] = toWorld(x, z);
    physics.createCollider(rapier.ColliderDesc.cuboid(halfX, tall / 2, halfZ)
      .setTranslation(wx, ground + tall / 2, wz).setRotation(turn));
  }

  // Lettering is drawn here, so it follows the language and the live skills.
  const notice = canvasPlane(1.3, 0.95, [520, 380]);
  drawWood(notice.context, 520, 380);
  notice.context.font = 'bold 54px Georgia, serif';
  t('cave.notice').split('\n').forEach((line, i) => carve(notice.context, line, 260, 95 + i * 85));
  notice.mesh.position.set(-3.6, 1.35, 0.62);
  model.add(notice.mesh);

  const screens = MONITORS.map(([x, y, z]) => {
    const screen = canvasPlane(0.9, 0.55, [360, 220]);
    screen.mesh.position.set(x, y, z + 0.015);
    model.add(screen.mesh);
    return screen;
  });
  const show = (groups: SkillGroup[]) => screens.forEach(({ context, texture }, index) => {
    context.fillStyle = '#16305c';
    context.fillRect(0, 0, 360, 220);
    context.fillStyle = '#d9f4ef';
    context.font = 'bold 44px ui-monospace, Menlo, Consolas, monospace';
    context.fillText(groups[index] ? skillTitle(groups[index]) : '…', 180, 110, 330);
    texture.needsUpdate = true;
  });
  show([]);

  // One warm lamp for the room; it casts no shadows.
  const lamp = new THREE.PointLight(0xffb866, 8, 8);
  lamp.position.set(0, 2.6, -2.2);
  model.add(lamp);

  const roof = model.getObjectByName('CaveRoof');
  const fan = model.getObjectByName('CaveFan');
  const robot = model.getObjectByName('CaveRobot');
  let elapsed = 0;

  return {
    show,
    update(delta: number, indoors: boolean) {
      elapsed += delta;
      if (roof) roof.visible = !indoors;
      fan?.rotateZ(delta * 5);
      if (robot) robot.rotation.y = Math.sin(elapsed * 0.7) * 0.35;
    },
  };
}
