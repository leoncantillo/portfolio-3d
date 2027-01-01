// World position to map image pixels. North (-z) is up. No DOM, no three.js.
export const MAP_VIEW = { size: 1024, center: [-8, -10], span: 118 };

export function toMap(x: number, z: number): [number, number] {
  const { size, center, span } = MAP_VIEW;
  return [((x - center[0]) / span + 0.5) * size, ((z - center[1]) / span + 0.5) * size];
}

/** Position as a percentage of the map, kept just inside its edges. */
export function toPercent(x: number, z: number): [number, number] {
  const [px, py] = toMap(x, z).map((value) => Math.min(97, Math.max(3, (value / MAP_VIEW.size) * 100)));
  return [px, py];
}
