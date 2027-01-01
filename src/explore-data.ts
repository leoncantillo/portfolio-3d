// Maths of the explore mode (see explore.ts). No DOM, no three.js, so Node can test it.
import { PARK_AT } from './park-data.ts';
import { ZONES, height } from './world.ts';

export type Vec3 = [number, number, number];
/** Where the camera stands and which way it looks. Yaw 0 looks at -z; negative pitch looks down. */
export interface Pose { at: Vec3; yaw: number; pitch: number }

const LOWEST = -Math.PI / 2 + 0.01;
const HIGHEST = 1.4;
const REACH = 120;
const CEILING = 150;

export const clampPitch = (pitch: number) => Math.min(HIGHEST, Math.max(LOWEST, pitch));

/** Keeps the camera above the ground and near the valley. */
export function clampAt([x, y, z]: Vec3): Vec3 {
  const far = Math.max(1, Math.hypot(x, z) / REACH);
  const cx = x / far, cz = z / far;
  return [cx, Math.min(CEILING, Math.max(height(cx, cz) + 0.3, y)), cz];
}

export function direction({ yaw, pitch }: Pick<Pose, 'yaw' | 'pitch'>): Vec3 {
  const flat = Math.cos(pitch);
  return [-Math.sin(yaw) * flat, Math.sin(pitch), -Math.cos(yaw) * flat];
}

export function poseLookingAt(at: Vec3, target: Vec3): Pose {
  const [dx, dy, dz] = [target[0] - at[0], target[1] - at[1], target[2] - at[2]];
  const flat = Math.hypot(dx, dz);
  return { at, yaw: flat < 1e-6 ? 0 : Math.atan2(-dx, -dz), pitch: clampPitch(Math.atan2(dy, flat)) };
}

/** Reads "x,y,z,tx,ty,tz"; anything else gives null. */
export function parsePose(text: string | null): Pose | null {
  const parts = (text ?? '').split(',');
  const n = parts.map(Number);
  if (n.length !== 6 || parts.some((part) => !part.trim()) || !n.every(Number.isFinite)) return null;
  return poseLookingAt(clampAt([n[0], n[1], n[2]]), [n[3], n[4], n[5]]);
}

/** The opposite of parsePose, with the target 10 m ahead. */
export function formatPose(pose: Pose): string {
  const ahead = direction(pose);
  return [...pose.at, ...pose.at.map((value, i) => value + ahead[i] * 10)].map((value) => +value.toFixed(2)).join(',');
}

/** The ground point in the middle of the view, or the one below the camera when it looks at the sky. */
export function groundAhead(pose: Pose): Vec3 {
  const ahead = direction(pose);
  const [x, y, z] = pose.at;
  let before = 0;
  for (let d = 0.25; d < 200; d += 0.25) {
    if (y + ahead[1] * d <= height(x + ahead[0] * d, z + ahead[2] * d)) {
      const mid = (before + d) / 2;
      const gx = x + ahead[0] * mid, gz = z + ahead[2] * mid;
      return [gx, height(gx, gz), gz];
    }
    before = d;
  }
  return [x, height(x, z), z];
}

/** Views to jump to. */
export const PLACES: { id: string; name: string; pose: Pose }[] = [
  ...ZONES.map(({ id, name, at: [x, z], radius }) => {
    const ground = height(x, z);
    return { id, name, pose: poseLookingAt(clampAt([x, ground + radius * 1.1, z + radius * 1.5]), [x, ground, z]) };
  }),
  { id: 'park', name: 'El parque', pose: poseLookingAt(clampAt([-31.5, 4.6, 34]), [PARK_AT[0], 1, PARK_AT[1]]) },
  { id: 'top', name: 'Todo el valle', pose: { at: [0, 135, 0], yaw: 0, pitch: LOWEST } },
];
