// The lake: about text, the career timeline from the projects, and the CV. Built with textContent only.
import * as THREE from 'three/webgpu';
import { litMap, toon } from './toon.ts';
import { addPostCollider, drawWood, carve } from './wood.ts';
import type RAPIER from '@dimforge/rapier3d-compat';
import { safeHref, type Project } from './project-data.ts';
import { CV_URL } from './site-links.ts';
import { LAKE_BOARD_AT, timeline, yearsOfPractice } from './lake-data.ts';

export function createLakeBoard(scene: THREE.Scene, height: (x: number, z: number) => number, physics: RAPIER.World, rapier: typeof RAPIER) {
  const [x, z] = LAKE_BOARD_AT;
  const group = new THREE.Group();
  group.position.set(x, height(x, z), z);
  group.rotation.y = Math.atan2(-x, -z);
  const post = new THREE.Mesh(new THREE.BoxGeometry(0.3, 2, 0.3), toon(0x6e4a32));
  post.position.y = 1;
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 320;
  const context = canvas.getContext('2d')!;
  drawWood(context, canvas.width, canvas.height);
  context.textAlign = 'center';
  context.font = 'bold 80px Georgia, serif';
  carve(context, 'Sobre mí', 256, 170);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const signMaterial = litMap(texture);
  // A thin carved board: the text shows on both faces, so it reads from every side.
  const edge = toon(0xa77b52);
  const sign = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.0, 0.04), [edge, edge, edge, edge, signMaterial, signMaterial]);
  addPostCollider(physics, rapier, x, height(x, z), z, 1.0, 0.25);
  sign.position.set(0, 1.9, 0.18);
  group.add(post, sign);
  scene.add(group);
}

export function createLakeDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#lake-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  const heading = (tag: string, value: string) => {
    const element = document.createElement(tag);
    element.textContent = value;
    return element;
  };
  return {
    open(projects: Project[], year = new Date().getFullYear()) {
      const years = yearsOfPractice(year);
      const about = document.createElement('p');
      about.textContent = `Soy desarrollador backend con más de ${years} años de formación y práctica: arquitectura, lógica de negocio, APIs REST y modelado de datos relacionales. También manejo React en el frontend cuando el proyecto lo requiere.`;
      const events = timeline(projects);
      const list = document.createElement('ol');
      events.forEach(({ date, title, role }) => {
        const item = document.createElement('li');
        item.append(heading('strong', date), ` ${title}`);
        if (role) item.append(` · ${role}`);
        list.append(item);
      });
      const cv = document.createElement('a');
      cv.href = safeHref(CV_URL) ?? '#';
      cv.target = '_blank';
      cv.rel = 'noopener noreferrer';
      cv.textContent = 'Ver curriculum';
      body.replaceChildren(heading('h2', 'Sobre mí'), about, heading('h3', 'Trayectoria'), list, cv);
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}
