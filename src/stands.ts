// The workshop stands: each shows a project's cover on a screen and can be approached.
import * as THREE from 'three/webgpu';
import { litMap } from './toon.ts';
import { MEDIA_BASE, type Project } from './projects.ts';
import { STANDS } from './layout.ts';
import type { Point } from './world.ts';
import type { Workshop } from './workshop.ts';

const REACH = 2.4;
const SPEED: Record<string, number> = { Spin_InnerPlanet: 1.4, Spin_OuterPlanet: 0.5 };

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

  // The moving parts of the figures, named by how they move (tools/build_workshop.py).
  let movers: { part: THREE.Object3D; kind: string; y: number; scale: THREE.Vector3; turn: THREE.Euler }[] = [];
  let elapsed = 0;

  /** Stands the figure of each project in front of its screen; the generic one goes beside it. */
  const place = () => {
    movers = [];
    screens.forEach(({ group }, index) => {
      figureAt[index]?.removeFromParent();
      figureAt[index] = undefined;
      const figure = figures && projects[index] ? figures.figure(projects[index].slug) : null;
      // A carved figure replaces the screen; a project without one keeps the screen.
      const board = group.children;
      const generic = figure?.name === 'Figure_default';
      board.forEach((child) => { child.visible = !figure || generic; });
      if (!figure) return;
      // The figure stands on the block, in front of where the screen was (towards the plaza).
      // Projects without their own figure keep the screen, with the gear at its side.
      figure.position.set(generic ? 0.25 : 0, -0.45, generic ? 0.22 : 0);
      group.add(figure);
      figureAt[index] = figure;
      figure.traverse((part) => {
        const kind = /^(Spin|Turn|Swing|Beat|Bob)_/.exec(part.name)?.[1];
        if (kind) movers.push({ part, kind, y: part.position.y, scale: part.scale.clone(), turn: part.rotation.clone() });
      });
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
    update(delta: number) {
      elapsed += delta;
      for (const { part, kind, y, scale, turn } of movers) {
        // Each planet keeps its own pace.
        if (kind === 'Spin') part.rotation.y += delta * (SPEED[part.name] ?? 0.9);
        else if (kind === 'Turn') part.rotation.z -= delta * 0.9;
        else if (kind === 'Swing') part.rotation.z = turn.z + (0.5 + 0.5 * Math.sin(elapsed * 0.9)) * 1.1;
        else if (kind === 'Beat') part.scale.copy(scale).multiplyScalar(1 + Math.max(0, Math.sin(elapsed * 5)) ** 4 * 0.14);
        else part.position.y = y + Math.sin(elapsed * 2) * 0.06;
      }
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
