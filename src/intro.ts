// The entrance: the village waits inside a small circle until the visitor starts.
import { GO_SECONDS, introRadius, introVeil } from './intro-data.ts';
import type { Reveal } from './environment.ts';

const START_KEYS = ['Enter', 'Space', 'KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'];

export function createIntro(reveal: Reveal, at: { x: number; z: number }, skip: boolean) {
  const screen = document.getElementById('start')!;
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let open = 0;
  let go: number | null = null;
  let over = skip;
  const begin = () => {
    if (over || go !== null) return;
    go = still ? GO_SECONDS : 0;
    screen.hidden = true;
    document.body.classList.remove('intro');
  };
  if (!skip) {
    reveal.center.value.set(at.x, at.z);
    reveal.radius.value = 0;
    reveal.veil.value = 1;
    screen.hidden = false;
    document.body.classList.add('intro');
    screen.querySelector('button')!.addEventListener('click', begin);
    addEventListener('keydown', (event) => { if (START_KEYS.includes(event.code)) begin(); });
  }

  return {
    started: () => over || go !== null,
    /** Advances the circle. Returns how far the entrance is, from 0 (waiting) to 1 (over). */
    update(delta: number): number {
      if (over) return 1;
      open = still ? Infinity : open + delta;
      if (go !== null) go += delta;
      const progress = Math.min(1, (go ?? 0) / GO_SECONDS);
      over = progress === 1;
      reveal.radius.value = over ? 10_000 : introRadius(open, go ?? 0);
      reveal.veil.value = introVeil(progress);
      return progress;
    },
  };
}
