// Footprints: a square grid around the plaza, 255 = freshly stepped. No three.js.
export const TRAIL = { size: 256, extent: 40 };
const RECOVERY_PER_SECOND = 32;

export function createTrail() {
  const { size, extent } = TRAIL;
  const data = new Uint8Array(size * size);
  const cell = extent / size;
  let pending = 0;
  return {
    data,
    stamp(x: number, z: number, radius: number) {
      const cx = (x + extent / 2) / cell;
      const cz = (z + extent / 2) / cell;
      const r = radius / cell;
      for (let j = Math.max(0, Math.floor(cz - r)); j <= Math.min(size - 1, Math.ceil(cz + r)); j++) {
        for (let i = Math.max(0, Math.floor(cx - r)); i <= Math.min(size - 1, Math.ceil(cx + r)); i++) {
          const strength = Math.min(1, 2 * (1 - Math.hypot(i + 0.5 - cx, j + 0.5 - cz) / r));
          if (strength > 0) data[j * size + i] = Math.max(data[j * size + i], Math.round(strength * 255));
        }
      }
    },
    fade(delta: number) {
      // Whole steps only, so slow frames and fast frames recover at the same rate.
      pending += delta * RECOVERY_PER_SECOND;
      const step = Math.floor(pending);
      if (step === 0) return;
      pending -= step;
      for (let k = 0; k < data.length; k++) data[k] = data[k] > step ? data[k] - step : 0;
    },
  };
}
