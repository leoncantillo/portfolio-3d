// The third person camera: it settles behind León while he walks, and the visitor can look around.

/** Elevation of the camera over León, in radians; negative values look up at the sky. */
export const PITCH = { rest: 0.34, min: -0.1, max: 1.15 };
/** Seconds after looking around before the camera starts back. */
const HOLD = 1;

export interface View { yaw: number; pitch: number; idle: number }

const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));

/** A drag of (dx, dy) pixels: like turning the head. */
export function look(view: View, dx: number, dy: number) {
  view.yaw -= dx * 0.005;
  view.pitch = Math.min(PITCH.max, Math.max(PITCH.min, view.pitch + dy * 0.004));
  view.idle = 0;
}

/**
 * One frame. `heading` is where León walks (atan2(x, z)), or null while he stands:
 * the view then stays where it was left.
 */
export function follow(view: View, heading: number | null, held: boolean, delta: number) {
  view.idle = held ? 0 : view.idle + delta;
  if (heading === null || view.idle < HOLD) return;
  // Behind him. Walking towards the camera barely turns it, so it never whips around.
  const off = wrap(heading - Math.PI - view.yaw);
  view.yaw += off * (1 - Math.exp(-1.8 * ((1 + Math.cos(off)) / 2) * delta));
  view.pitch += (PITCH.rest - view.pitch) * (1 - Math.exp(-1.5 * delta));
}
