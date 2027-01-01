// The cave: three skill stacks. Approach one and press Enter (or tap) to read the groups.
import * as THREE from 'three/webgpu';
import snapshot from './data/skills.json';
import { litMap, toon } from './toon.ts';
import { parseSkills, SKILLS_URL, type SkillGroup } from './skill-data.ts';
import { CAVE_STACKS, nearStack } from './skill-data.ts';
export { CAVE_STACKS, nearStack };

const TIMEOUT_MS = 4000;
export function snapshotSkills(): SkillGroup[] {
  return parseSkills(snapshot);
}

/** Fetches the live skills in the background; calls onLive only if it answers in time and is valid. */
export function refreshSkills(onLive: (groups: SkillGroup[]) => void, fetcher: typeof fetch = fetch) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  fetcher(SKILLS_URL, { signal: controller.signal })
    .then((response) => response.json())
    .then((body) => {
      const live = parseSkills(body);
      if (live.length > 0) onLive(live);
    })
    .catch(() => {
      // Offline or asleep: the snapshot stays.
    })
    .finally(() => clearTimeout(timer));
}

/** The skills dialog: built with textContent only. */
export function createSkillsDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#skills-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  return {
    open(groups: SkillGroup[]) {
      body.replaceChildren(...groups.map((group) => {
        const section = document.createElement('section');
        const title = document.createElement('h3');
        title.textContent = group.title;
        const list = document.createElement('ul');
        group.skills.forEach(({ label }) => {
          const item = document.createElement('li');
          item.textContent = label;
          list.append(item);
        });
        section.append(title, list);
        return section;
      }));
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}

/** Three stacks of wood at the cave mouth, each carrying a sign with one skill group. */
export function createCave(scene: THREE.Scene, height: (x: number, z: number) => number) {
  const wood = toon(0x6e4a32);
  const signs = CAVE_STACKS.map(([x, z]) => {
    const group = new THREE.Group();
    group.position.set(x, height(x, z), z);
    group.rotation.y = Math.atan2(-x, -z);
    const post = new THREE.Mesh(new THREE.BoxGeometry(1.2, 2.2, 0.5), wood);
    post.position.y = 1.1;
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 640;
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.38), litMap(texture));
    sign.position.set(0, 1.5, 0.27);
    group.add(post, sign);
    scene.add(group);
    return { canvas, texture, sign };
  });
  const draw = (canvas: HTMLCanvasElement, group?: SkillGroup) => {
    const context = canvas.getContext('2d')!;
    context.fillStyle = '#c59a68';
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = '#3b2616';
    context.textAlign = 'center';
    context.font = 'bold 64px system-ui, sans-serif';
    context.fillText(group?.title ?? '…', 256, 90);
    context.font = '40px system-ui, sans-serif';
    (group?.skills ?? []).slice(0, 10).forEach(({ label }, i) => context.fillText(label, 256, 170 + i * 46));
  };
  signs.forEach(({ canvas }) => draw(canvas));

  return {
    show(groups: SkillGroup[]) {
      signs.forEach(({ canvas, texture }, index) => {
        draw(canvas, groups[index]);
        texture.needsUpdate = true;
      });
    },
  };
}
