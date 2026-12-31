// Time of day: where the sun or the moon is, and the colours of sky, light and fog. No three.js.
export type Vec3 = [number, number, number];

/** The sun's path leans a little south of east-west (+z is south). */
const AZIMUTH = Math.PI / 6;
/** Below about 8° the light is too flat, so shadows keep a minimum height. */
const MIN_HEIGHT = 0.14;

interface Key {
  hour: number;
  top: number; bottom: number; fog: number;
  light: number; lightIntensity: number;
  sky: number; ground: number; skyIntensity: number;
  night: number;
}

const NIGHT = { top: 0x0d1830, bottom: 0x233552, fog: 0x1a2536, light: 0xa8bde6, lightIntensity: 0.4,
  sky: 0x3a4a6e, ground: 0x1d2a20, skyIntensity: 0.8, night: 1 };

/** Keys are the approved late-afternoon look at 17:00 and the rest of the day around it. */
const KEYS: Key[] = [
  { hour: 0, ...NIGHT },
  { hour: 5, ...NIGHT },
  { hour: 6.5, top: 0x5a6f8f, bottom: 0xf2a46b, fog: 0xe9b48a, light: 0xffb070, lightIntensity: 1.4,
    sky: 0xcfd6e6, ground: 0x4a5a3a, skyIntensity: 1.1, night: 0.35 },
  { hour: 9, top: 0x6aa0c8, bottom: 0xf7d8a8, fog: 0xf2dcb8, light: 0xffe0b0, lightIntensity: 2.2,
    sky: 0xe4ecf2, ground: 0x6b7a4a, skyIntensity: 1.8, night: 0 },
  { hour: 12, top: 0x4f8fc8, bottom: 0xe9f0e0, fog: 0xdfe9ec, light: 0xfff4e0, lightIntensity: 2.6,
    sky: 0xe4f0ff, ground: 0x6b7a4a, skyIntensity: 2.0, night: 0 },
  { hour: 17, top: 0x5c85a8, bottom: 0xeda861, fog: 0xf0cfa0, light: 0xffc57d, lightIntensity: 2.4,
    sky: 0xe4ecf2, ground: 0x6b7a4a, skyIntensity: 1.9, night: 0 },
  { hour: 18.5, top: 0x4a5f8a, bottom: 0xf08a4a, fog: 0xe89a6a, light: 0xff8a4a, lightIntensity: 1.8,
    sky: 0x9aa8c0, ground: 0x4a4a32, skyIntensity: 1.3, night: 0.2 },
  { hour: 19.5, top: 0x2a3a5c, bottom: 0xc0623f, fog: 0x6a4a5a, light: 0xff7050, lightIntensity: 0.4,
    sky: 0x6a7aa0, ground: 0x2e3a2a, skyIntensity: 0.9, night: 0.6 },
  { hour: 21, ...NIGHT },
];

const mixInt = (a: number, b: number, t: number) => {
  const channel = (shift: number) => Math.round(((a >> shift) & 255) * (1 - t) + ((b >> shift) & 255) * t);
  return (channel(16) << 16) | (channel(8) << 8) | channel(0);
};
const mixNumber = (a: number, b: number, t: number) => a * (1 - t) + b * t;
const smooth = (t: number) => { const x = Math.min(1, Math.max(0, t)); return x * x * (3 - 2 * x); };

export interface Sky {
  top: number; bottom: number; fog: number;
  light: number; lightIntensity: number;
  sky: number; ground: number; skyIntensity: number;
  night: number;
}

/** Colours and strengths for a time of day, interpolated between keys. */
export function skyAt(hour: number): Sky {
  const h = ((hour % 24) + 24) % 24;
  const index = KEYS.findLastIndex((key) => key.hour <= h);
  const a = KEYS[index];
  const b = KEYS[index + 1] ?? { ...KEYS[0], hour: 24 };
  const t = (h - a.hour) / (b.hour - a.hour);
  return {
    top: mixInt(a.top, b.top, t), bottom: mixInt(a.bottom, b.bottom, t), fog: mixInt(a.fog, b.fog, t),
    light: mixInt(a.light, b.light, t), lightIntensity: mixNumber(a.lightIntensity, b.lightIntensity, t),
    sky: mixInt(a.sky, b.sky, t), ground: mixInt(a.ground, b.ground, t),
    skyIntensity: mixNumber(a.skyIntensity, b.skyIntensity, t), night: mixNumber(a.night, b.night, t),
  };
}

/**
 * The one directional light: the sun by day, the moon by night.
 * Its strength fades through the horizon, so switching from sun to moon is not visible.
 */
export function lightAt(hour: number): { dir: Vec3; intensity: number; color: number; sky: Sky } {
  const angle = ((hour - 6) / 12) * Math.PI;
  const up = Math.sin(angle);
  const across = Math.cos(angle);
  const day = up > 0;
  const side = day ? 1 : -1;
  const raw: Vec3 = [side * across * Math.cos(AZIMUTH), Math.max(side * up, MIN_HEIGHT), side * across * Math.sin(AZIMUTH)];
  const length = Math.hypot(...raw);
  const dir = raw.map((value) => value / length) as Vec3;
  const sky = skyAt(hour);
  const amount = smooth((day ? up : -up) / 0.25);
  // The moon is always moonlight: the sunset colour must not tint it.
  return day
    ? { dir, intensity: sky.lightIntensity * amount, color: sky.light, sky }
    : { dir, intensity: NIGHT.lightIntensity * amount, color: NIGHT.light, sky };
}
