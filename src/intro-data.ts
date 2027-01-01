// How big the lit circle is during the entrance. No three.js, so Node can test it.
export const OPEN_RADIUS = 4;
/** Past this distance everything in view is uncovered. */
export const FULL_RADIUS = 70;
export const OPEN_SECONDS = 0.9;
export const GO_SECONDS = 1.8;

const clamp = (value: number) => Math.min(1, Math.max(0, value));

/** How dark the uncovered part stays: full for the first half, then it fades out smoothly. */
export function introVeil(progress: number): number {
  const t = clamp(progress * 2 - 1);
  return 1 - t * t * (3 - 2 * t);
}

/** open: seconds since the circle appeared; go: seconds since the visitor started. */
export function introRadius(open: number, go: number): number {
  const small = OPEN_RADIUS * (1 - (1 - clamp(open / OPEN_SECONDS)) ** 3);
  // Slow at first, then it sweeps the village.
  return small + (FULL_RADIUS - OPEN_RADIUS) * clamp(go / GO_SECONDS) ** 3;
}
