// Virtual joystick: finger offset to movement. No DOM, no three.js.
const DEAD_ZONE = 0.18;
const RUN_FROM = 0.92;

export function readStick(dx: number, dy: number, radius: number) {
  const length = Math.hypot(dx, dy);
  const push = Math.min(1, length / radius);
  if (push < DEAD_ZONE) return { x: 0, z: 0, run: false };
  return { x: dx / length, z: dy / length, run: push >= RUN_FROM };
}
