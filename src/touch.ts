// Joystick on the left; elsewhere, drag to turn and pinch, wheel or +/- to zoom.
import { readStick } from './stick.ts';

/** onZoom receives a distance factor: above 1 moves the camera away. */
export function createControls(canvas: HTMLElement, onTurn: (dx: number, dy: number) => void, onZoom: (factor: number) => void,
  onTap: (x: number, y: number) => void = () => {}) {
  const pad = document.getElementById('stick')!;
  const knob = pad.firstElementChild as HTMLElement;
  let stick = { x: 0, z: 0, run: false };
  let finger: number | null = null;
  const fingers = new Map<number, { x: number; y: number }>();

  const capture = (element: HTMLElement, id: number) => {
    try { element.setPointerCapture(id); } catch { /* synthetic pointers cannot be captured */ }
  };
  const moveStick = (event: PointerEvent) => {
    const box = pad.getBoundingClientRect();
    const radius = box.width / 2;
    const dx = event.clientX - box.left - radius;
    const dy = event.clientY - box.top - radius;
    stick = readStick(dx, dy, radius);
    const reach = Math.min(1, radius / (Math.hypot(dx, dy) || 1));
    knob.style.transform = `translate(${dx * reach}px, ${dy * reach}px)`;
  };
  const release = () => {
    finger = null;
    stick = { x: 0, z: 0, run: false };
    knob.style.transform = '';
  };

  pad.addEventListener('pointerdown', (event) => {
    if (finger !== null) return;
    finger = event.pointerId;
    capture(pad, finger);
    moveStick(event);
  });
  pad.addEventListener('pointermove', (event) => { if (event.pointerId === finger) moveStick(event); });
  // One finger on the view turns the camera, two pinch to zoom.
  const spread = () => {
    const [a, b] = [...fingers.values()];
    return Math.hypot(a.x - b.x, a.y - b.y);
  };
  // A short press that barely moves is a tap on what is under the finger.
  let press: { id: number; x: number; y: number; at: number } | null = null;
  canvas.addEventListener('pointerup', (event) => {
    if (press?.id === event.pointerId && event.timeStamp - press.at < 400
      && Math.hypot(event.clientX - press.x, event.clientY - press.y) < 12) onTap(event.clientX, event.clientY);
    press = null;
  });
  canvas.addEventListener('pointerdown', (event) => {
    press = fingers.size === 0 ? { id: event.pointerId, x: event.clientX, y: event.clientY, at: event.timeStamp } : null;
    fingers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    capture(canvas, event.pointerId);
  });
  canvas.addEventListener('pointermove', (event) => {
    const point = fingers.get(event.pointerId);
    if (!point) return;
    if (fingers.size === 1) {
      onTurn(event.clientX - point.x, event.clientY - point.y);
      point.x = event.clientX;
      point.y = event.clientY;
      return;
    }
    const before = spread();
    point.x = event.clientX;
    point.y = event.clientY;
    const after = spread();
    if (before > 0 && after > 0) onZoom(before / after);
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    pad.addEventListener(type, (event) => { if ((event as PointerEvent).pointerId === finger) release(); });
    canvas.addEventListener(type, (event) => fingers.delete((event as PointerEvent).pointerId));
  }

  canvas.addEventListener('wheel', (event) => {
    event.preventDefault();
    const pixels = event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? innerHeight : 1);
    // A trackpad pinch arrives as a wheel with ctrlKey and small steps.
    onZoom(Math.exp(pixels * (event.ctrlKey ? 0.01 : 0.0012)));
  }, { passive: false });
  // By character: + and - sit on other physical keys on a Spanish keyboard.
  addEventListener('keydown', (event) => {
    if (event.ctrlKey || event.metaKey) return;
    if (event.key === '+' || event.key === '-') onZoom(event.key === '+' ? 1 / 1.15 : 1.15);
  });
  const reset = () => { release(); fingers.clear(); };
  addEventListener('blur', reset);

  /** Whether the visitor is holding the view. */
  return { stick: () => stick, looking: () => fingers.size > 0, reset };
}
