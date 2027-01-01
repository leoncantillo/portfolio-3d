// The dock: contact links on a wooden board. Approach and press Enter (or tap) to read them.
import * as THREE from 'three/webgpu';
import { litMap, toon } from './toon.ts';
import { addPostCollider, drawWood, carve } from './wood.ts';
import type RAPIER from '@dimforge/rapier3d-compat';
import { CONTACT_LINKS, EMAIL, CONTACT_AT, safeHref } from './contact-data.ts';
import { t } from './i18n.ts';

/** Board at the end of the dock. */
export function createContactBoard(scene: THREE.Scene, height: (x: number, z: number) => number, physics: RAPIER.World, rapier: typeof RAPIER) {
  const [x, z] = CONTACT_AT;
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
  carve(context, t('sign.contact'), 256, 170);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const signMaterial = litMap(texture);
  // A thin carved board: the text shows on both faces, so it reads from every side.
  const edge = toon(0xa77b52);
  const sign = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.0, 0.45), [edge, edge, edge, edge, signMaterial, signMaterial]);
  addPostCollider(physics, rapier, x, height(x, z), z, 1.0, 0.25);
  sign.position.set(0, 1.9, 0);
  group.add(post, sign);
  scene.add(group);
}

/** Copies the mail address and says so on the button. Falls back to a hidden field where the clipboard API is blocked. */
async function copyEmail(button: HTMLButtonElement) {
  let copied = false;
  try {
    await navigator.clipboard.writeText(EMAIL);
    copied = true;
  } catch {
    const field = document.createElement('textarea');
    field.value = EMAIL;
    field.setAttribute('readonly', '');
    field.style.position = 'fixed';
    field.style.opacity = '0';
    document.body.append(field);
    field.select();
    copied = document.execCommand('copy');
    field.remove();
  }
  button.textContent = copied ? t('contact.copied') : t('contact.copyFailed');
  window.setTimeout(() => { button.textContent = t('contact.copy'); }, 2500);
}

/** The contact dialog: built with textContent only; the mail address is copied with a button. */
export function createContactDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#tower-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  return {
    open() {
      const list = document.createElement('ul');
      CONTACT_LINKS.forEach(({ labelKey, href, copy }) => {
        const item = document.createElement('li');
        const safe = href.startsWith('mailto:') ? href : safeHref(href);
        if (!safe) return;
        const link = document.createElement('a');
        link.href = safe;
        link.textContent = t(labelKey);
        if (!safe.startsWith('mailto:')) { link.target = '_blank'; link.rel = 'noopener noreferrer'; }
        item.append(link);
        if (copy) {
          const button = document.createElement('button');
          button.type = 'button';
          button.textContent = t('contact.copy');
          button.addEventListener('click', () => { void copyEmail(button); });
          item.append(' ', button);
        }
        list.append(item);
      });
      const title = document.createElement('h2');
      title.textContent = t('contact.title');
      body.replaceChildren(title, list);
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}
