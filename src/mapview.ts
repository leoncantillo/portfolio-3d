// World position to map image pixels. North (-z) is up. No DOM, no three.js.
export const MAP_VIEW = { size: 1024, center: [1, -1], span: 82 };

export function toMap(x: number, z: number): [number, number] {
  const { size, center, span } = MAP_VIEW;
  return [((x - center[0]) / span + 0.5) * size, ((z - center[1]) / span + 0.5) * size];
}
