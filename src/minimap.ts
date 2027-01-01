// Corner map: live position, tap to enlarge and pick a destination.
import { t, type Key } from './i18n.ts';
import { drawBase } from './mapdraw.ts';
import { toPercent } from './mapview.ts';
import { ZONES } from './world.ts';

const place = (element: HTMLElement, x: number, z: number) => {
  const [left, top] = toPercent(x, z);
  element.style.left = `${left}%`;
  element.style.top = `${top}%`;
};

export function createMinimap(onOpen: () => void) {
  const button = document.getElementById('minimap') as HTMLButtonElement;
  const overlay = document.getElementById('map')!;
  const sheet = overlay.querySelector<HTMLElement>('.sheet')!;
  const image = drawBase().toDataURL();
  const views = [button, sheet].map((view) => {
    view.style.backgroundImage = `url(${image})`;
    const flag = view.appendChild(Object.assign(document.createElement('i'), { className: 'flag', hidden: true }));
    const me = view.appendChild(Object.assign(document.createElement('i'), { className: 'me' }));
    return { me, flag };
  });

  let destination: string | null = null;
  const names = new Map<string, HTMLButtonElement>();
  const select = (id: string | null) => {
    destination = id;
    const zone = ZONES.find((item) => item.id === id);
    for (const { flag } of views) {
      flag.hidden = !zone;
      if (zone) place(flag, ...zone.at);
    }
    for (const [name, element] of names) element.setAttribute('aria-pressed', String(name === id));
  };

  const open = (value: boolean) => {
    overlay.hidden = !value;
    if (value) onOpen();
    (document.activeElement as HTMLElement | null)?.blur();
  };
  for (const { id, at } of ZONES) {
    const element = Object.assign(document.createElement('button'), { type: 'button', textContent: t(`zone.${id}` as Key), className: 'zone' });
    element.setAttribute('aria-pressed', 'false');
    place(element, ...at);
    element.addEventListener('click', () => {
      select(destination === id ? null : id);
      open(false);
    });
    names.set(id, element);
    sheet.append(element);
  }

  button.addEventListener('click', () => open(true));
  overlay.querySelector('.close')!.addEventListener('click', () => open(false));
  overlay.addEventListener('click', (event) => { if (event.target === overlay) open(false); });
  addEventListener('keydown', (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
    if (event.code === 'KeyM') open(!!overlay.hidden);
    if (event.code === 'Escape') open(false);
  });

  return {
    isOpen: () => !overlay.hidden,
    /** facing is León's rotation: 0 looks south (+z). */
    update(x: number, z: number, facing: number, zone: string | undefined) {
      if (destination && zone === destination) select(null);
      for (const { me } of views) {
        place(me, x, z);
        me.style.transform = `translate(-50%, -50%) rotate(${Math.PI - facing}rad)`;
      }
    },
  };
}
