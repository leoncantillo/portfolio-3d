// The tower: contact links on a wooden board. Approach and press Enter (or tap) to read them.
import * as THREE from 'three/webgpu';
import { litMap, toon } from './toon.ts';
import { drawWood, carve } from './wood.ts';
import { CONTACT_LINKS, EMAIL, TOWER_AT, safeHref } from './tower-data.ts';

/** Board at the foot of the tower. */
export function createTowerBoard(scene: THREE.Scene, height: (x: number, z: number) => number) {
  const [x, z] = TOWER_AT;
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
  carve(context, 'Contacto', 256, 170);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.6, 1), litMap(texture));
  sign.position.set(0, 1.9, 0.18);
  group.add(post, sign);
  scene.add(group);
}

/** The contact dialog: built with textContent only; the mail address is copied with a button. */
export function createContactDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#tower-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  return {
    open() {
      const list = document.createElement('ul');
      CONTACT_LINKS.forEach(({ label, href, copy }) => {
        const item = document.createElement('li');
        const safe = href.startsWith('mailto:') ? href : safeHref(href);
        if (!safe) return;
        const link = document.createElement('a');
        link.href = safe;
        link.textContent = label;
        if (!safe.startsWith('mailto:')) { link.target = '_blank'; link.rel = 'noopener noreferrer'; }
        item.append(link);
        if (copy) {
          const button = document.createElement('button');
          button.type = 'button';
          button.textContent = 'Copiar';
          button.addEventListener('click', () => { navigator.clipboard?.writeText(EMAIL).catch(() => {}); });
          item.append(' ', button);
        }
        list.append(item);
      });
      const title = document.createElement('h2');
      title.textContent = 'Contacto';
      body.replaceChildren(title, list);
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}
