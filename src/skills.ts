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

/** Carved wood: grain lines and a dark engraved letter with a light edge, so text looks cut into the board. */
export function drawWood(context: CanvasRenderingContext2D, width: number, height: number) {
  const base = context.createLinearGradient(0, 0, width, height);
  base.addColorStop(0, '#b98a5a');
  base.addColorStop(1, '#9c6f43');
  context.fillStyle = base;
  context.fillRect(0, 0, width, height);
  for (let line = 0; line < 60; line++) {
    const y0 = (line / 60) * height + ((line * 37) % 13);
    context.strokeStyle = line % 3 ? 'rgba(70,40,18,0.12)' : 'rgba(255,220,170,0.10)';
    context.lineWidth = 1 + (line % 4);
    context.beginPath();
    for (let x = 0; x <= width; x += 16) {
      const y = y0 + Math.sin(x / 70 + line) * 5;
      if (x === 0) context.moveTo(x, y); else context.lineTo(x, y);
    }
    context.stroke();
  }
}

/** Text cut into wood: a light edge below and a dark engraved fill. */
export function carve(context: CanvasRenderingContext2D, text: string, x: number, y: number) {
  context.fillStyle = 'rgba(255,225,180,0.55)';
  context.fillText(text, x, y + 2);
  context.fillStyle = '#3a2413';
  context.fillText(text, x, y);
}

/** The skills dialog: one group at a time, large, carved into a wooden board. Built with textContent only. */
export function createSkillsDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#skills-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  return {
    open(group: SkillGroup) {
      const title = document.createElement('h2');
      title.textContent = group.title;
      const list = document.createElement('ul');
      group.skills.forEach(({ label }) => {
        const item = document.createElement('li');
        item.textContent = label;
        list.append(item);
      });
      body.replaceChildren(title, list);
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
    drawWood(context, canvas.width, canvas.height);
    context.textAlign = 'center';
    context.font = 'bold 70px Georgia, serif';
    carve(context, group?.title ?? '…', 256, 100);
    context.font = 'bold 42px Georgia, serif';
    (group?.skills ?? []).slice(0, 10).forEach(({ label }, i) => carve(context, label, 256, 190 + i * 48));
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
