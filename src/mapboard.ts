// The "you are here" board, drawn from the same data as the world.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { t, type Key } from './i18n.ts';
import type { Prop } from './layout.ts';
import { drawBase } from './mapdraw.ts';
import { MAP_VIEW, toMap } from './mapview.ts';
import { litMap, seeThrough, toon } from './toon.ts';
import { ZONES, height, type Point } from './world.ts';

function drawMap(here: Point) {
  const { size } = MAP_VIEW;
  const canvas = drawBase();
  const context = canvas.getContext('2d')!;

  const label = (text: string, x: number, y: number, font: number, fill: string) => {
    context.font = `800 ${font}px system-ui, sans-serif`;
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    const half = context.measureText(text).width / 2 + 8;
    const clamped = Math.min(size - half, Math.max(half, x));
    const inside = Math.max(font * 0.65, y);
    context.lineWidth = font * 0.28;
    context.strokeStyle = '#1d2b1f';
    context.strokeText(text, clamped, inside);
    context.fillStyle = fill;
    context.fillText(text, clamped, inside);
  };
  for (const { id, at } of ZONES) {
    const [x, y] = toMap(...at);
    label(t(`place.${id}` as Key).toUpperCase(), x, y + (id === 'plaza' ? 112 : -84), 80, '#f4efe2');
  }

  // A pin, recognisable by its shape, at the board itself.
  const [x, y] = toMap(...here);
  context.beginPath();
  context.arc(x, y - 58, 34, Math.PI * 0.8, Math.PI * 0.2);
  context.lineTo(x, y);
  context.closePath();
  context.fillStyle = '#e0533d';
  context.strokeStyle = '#fff';
  context.lineWidth = 9;
  context.fill();
  context.stroke();
  // Above the pin: below it, the text would hide the park.
  label(t('map.here1').toUpperCase(), x, y - 178, 60, '#ffd9cf');
  label(t('map.here2').toUpperCase(), x, y - 120, 60, '#ffd9cf');

  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  return map;
}

/** A screen in a wooden frame, with the map on both faces. */
export function createMapBoard(scene: THREE.Scene, physics: RAPIER.World, rapier: typeof RAPIER, { at, turn = 0 }: Prop) {
  const board = new THREE.Group();
  board.position.set(at[0], height(...at), at[1]);
  board.rotation.y = turn;
  const wood = seeThrough(toon(0x8a5f3f));
  const metal = seeThrough(toon(0x6d7675));
  const add = (geometry: THREE.BufferGeometry, material: THREE.Material, x: number, y: number, z = 0) => {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.set(x, y, z);
    mesh.castShadow = true;
    board.add(mesh);
    return mesh;
  };
  for (const x of [-1, 1]) add(new THREE.BoxGeometry(0.14, 2.6, 0.14), wood, x * 1.02, 1.3);
  add(new THREE.BoxGeometry(2.04, 1.98, 0.08), wood, 0, 1.55, -0.02);
  const map = seeThrough(litMap(drawMap(at)));
  add(new THREE.PlaneGeometry(1.88, 1.82), map, 0, 1.55, 0.03);
  add(new THREE.PlaneGeometry(1.88, 1.82), map, 0, 1.55, -0.07).rotation.y = Math.PI;
  add(new THREE.BoxGeometry(2.3, 0.12, 0.34), wood, 0, 2.62);
  // Antenna, and the cable that plugs the screen into a box on the ground.
  add(new THREE.CylinderGeometry(0.02, 0.02, 0.6), metal, 0.8, 2.98);
  for (const y of [3.06, 3.18]) add(new THREE.TorusGeometry(0.09 + (y - 3) * 0.4, 0.014, 6, 16), metal, 0.8, y).rotation.x = Math.PI / 2;
  add(new THREE.BoxGeometry(0.34, 0.24, 0.22), metal, -1.3, 0.12);
  const cable = new THREE.CatmullRomCurve3([[-0.9, 0.62, 0.02], [-1.2, 0.5, 0.08], [-1.34, 0.24, 0.02]]
    .map((p) => new THREE.Vector3(...(p as [number, number, number]))));
  add(new THREE.TubeGeometry(cable, 16, 0.025, 6), seeThrough(toon(0x2f4a44)), 0, 0);
  scene.add(board);
  physics.createCollider(rapier.ColliderDesc.cuboid(1.12, 1.3, 0.12)
    .setTranslation(at[0], board.position.y + 1.3, at[1]).setRotation(board.quaternion));
}
