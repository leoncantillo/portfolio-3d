// The workshop stands: each shows a project's cover on a screen and can be approached.
import * as THREE from 'three/webgpu';
import { litMap } from './toon.ts';
import { MEDIA_BASE, type Project } from './projects.ts';
import { STANDS } from './layout.ts';
import type { Point } from './world.ts';
import type { Workshop } from './workshop.ts';

const REACH = 2.4;

export function createStands(scene: THREE.Scene, height: (x: number, z: number) => number) {
  const loader = new THREE.TextureLoader();
  loader.setCrossOrigin('anonymous');
  const frame = new THREE.MeshBasicNodeMaterial({ color: 0x1d2b1f });
  const screens = STANDS.map(([x, z]: Point) => {
    const group = new THREE.Group();
    const y = height(x, z) + 1.35;
    group.position.set(x, y, z);
    // Face the middle of the plaza, where the visitor arrives.
    group.rotation.y = Math.atan2(-x, -z);
    const board = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.95, 0.06), frame);
    board.position.z = -0.04;
    const screen = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 0.85), new THREE.MeshBasicNodeMaterial({ color: 0x223250 }));
    screen.position.z = 0.0;
    group.add(board, screen);
    scene.add(group);
    return { group, screen, at: [x, z] as Point };
  });
  let projects: Project[] = [];
  let figures: Workshop | null = null;
  const figureAt: (THREE.Object3D | undefined)[] = [];

  /** Stands the figure of each project in front of its screen; projects without one keep the plain screen. */
  const place = () => {
    screens.forEach(({ group }, index) => {
      figureAt[index]?.removeFromParent();
      figureAt[index] = undefined;
      const figure = figures && projects[index] ? figures.figure(projects[index].slug) : null;
      // A carved figure replaces the screen; a project without one keeps the screen.
      const board = group.children;
      board.forEach((child) => { child.visible = !figure; });
      if (!figure) return;
      // The figure stands on the block, in front of where the screen was (towards the plaza).
      figure.position.set(0, -0.45, 0.45);
      group.add(figure);
      figureAt[index] = figure;
    });
  };

  return {
    /** Puts each project's cover on a stand, in order. Extra stands stay blank. */
    show(list: Project[]) {
      projects = list;
      screens.forEach(({ screen }, index) => {
        const project = projects[index];
        if (!project) return;
        loader.load(`${MEDIA_BASE}${project.featured.src}`, (texture) => {
          texture.colorSpace = THREE.SRGBColorSpace;
          screen.material = litMap(texture);
        });
      });
      place();
    },
    /** Figures for the projects, once the workshop model is loaded. */
    useFigures(workshop: Workshop) {
      figures = workshop;
      place();
    },
    /** Index of the stand within reach of (x, z), or null. */
    nearest(x: number, z: number): number | null {
      let best: number | null = null;
      let bestDistance = REACH;
      screens.forEach(({ at }, index) => {
        const distance = Math.hypot(x - at[0], z - at[1]);
        if (distance < bestDistance) { bestDistance = distance; best = index; }
      });
      return best;
    },
  };
}
