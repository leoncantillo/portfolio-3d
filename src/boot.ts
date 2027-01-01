// The loading screen (it lives in index.html, so it shows before any script runs).
import { t, type Key } from './i18n.ts';

export function createBoot(steps: number) {
  const screen = document.getElementById('boot')!;
  const ring = screen.querySelector<HTMLElement>('#boot-ring')!;
  let ready = 0;
  const text = (id: string, key: Key) => { document.getElementById(id)!.textContent = t(key); };
  return {
    /** One more part of the village is ready. */
    step() {
      ring.style.setProperty('--done', `${++ready / steps}turn`);
      ring.setAttribute('aria-valuenow', String(Math.round((ready / steps) * 100)));
    },
    done() { screen.remove(); },
    fail() {
      // Without WebGL 2 there is no village to retry.
      const supported = document.createElement('canvas').getContext('webgl2') !== null;
      text('boot-status', supported ? 'boot.failed' : 'boot.nowebgl');
      text('boot-detail', supported ? 'boot.failedDetail' : 'boot.nowebglDetail');
      ring.hidden = true;
      document.getElementById('boot-retry')!.hidden = !supported;
      screen.classList.add('failed');
    },
  };
}
