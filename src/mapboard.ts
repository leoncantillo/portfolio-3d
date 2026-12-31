// The "you are here" board in the plaza, drawn from the same data as the world.
import * as THREE from 'three/webgpu';
import { MAP_VIEW, toMap } from './mapview.ts';
import { seeThrough, toon } from './toon.ts';
import { BRIDGE, FOOTBRIDGE, LAKE, PATHS, RIVER, RIVER_HALF_WIDTH, ZONES, height, type Point } from './world.ts';

function drawMap(here: Point) {
  const { size, span } = MAP_VIEW;
  const scale = size / span;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const context = canvas.getContext('2d')!;
  context.fillStyle = '#8aa857';
  context.fillRect(0, 0, size, size);
  context.lineCap = context.lineJoin = 'round';

  const line = (points: readonly Point[], color: string, width: number) => {
    context.beginPath();
    points.forEach(([x, z]) => context.lineTo(...toMap(x, z)));
    context.strokeStyle = color;
    context.lineWidth = width * scale;
    context.stroke();
  };
  const disc = ([x, z]: Point, radius: number, color: string) => {
    context.beginPath();
    context.arc(...toMap(x, z), radius * scale, 0, Math.PI * 2);
    context.fillStyle = color;
    context.fill();
  };
  line(RIVER, '#4f9bb0', RIVER_HALF_WIDTH * 2);
  disc(LAKE.at, LAKE.radius, '#4f9bb0');
  for (const path of PATHS) line(path, '#c99f74', 2.4);
  for (const { at: [x, z], halfX: w, halfZ: d } of [BRIDGE, FOOTBRIDGE]) {
    context.fillStyle = '#7a5536';
    context.fillRect(...toMap(x - w, z - d), w * 2 * scale, d * 2 * scale);
  }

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
  for (const { id, name, at } of ZONES) {
    disc(at, 3.2, '#f4efe2');
    const [x, y] = toMap(...at);
    label(name.replace(/^(La|El) /, '').toUpperCase(), x, y + (id === 'plaza' ? 112 : -84), 80, '#f4efe2');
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
  label('USTED ESTÁ AQUÍ', x, y + 46, 68, '#ffd9cf');

  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 8;
  return map;
}

/** A screen in a wooden frame, facing the spawn point (+z). */
export function createMapBoard(scene: THREE.Scene, at: Point) {
  const board = new THREE.Group();
  board.position.set(at[0], height(...at), at[1]);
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
  add(new THREE.PlaneGeometry(1.88, 1.82), seeThrough(new THREE.MeshBasicNodeMaterial({ map: drawMap(at) })), 0, 1.55, 0.03);
  add(new THREE.BoxGeometry(2.3, 0.12, 0.34), wood, 0, 2.62);
  // Antenna, and the cable that plugs the screen into a box on the ground.
  add(new THREE.CylinderGeometry(0.02, 0.02, 0.6), metal, 0.8, 2.98);
  for (const y of [3.06, 3.18]) add(new THREE.TorusGeometry(0.09 + (y - 3) * 0.4, 0.014, 6, 16), metal, 0.8, y).rotation.x = Math.PI / 2;
  add(new THREE.BoxGeometry(0.34, 0.24, 0.22), metal, -1.3, 0.12);
  const cable = new THREE.CatmullRomCurve3([[-0.9, 0.62, 0.02], [-1.2, 0.5, 0.08], [-1.34, 0.24, 0.02]]
    .map((p) => new THREE.Vector3(...(p as [number, number, number]))));
  add(new THREE.TubeGeometry(cable, 16, 0.025, 6), seeThrough(toon(0x2f4a44)), 0, 0);
  scene.add(board);
}
