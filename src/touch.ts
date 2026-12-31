// Joystick on the left; dragging anywhere else turns the camera. Each finger is tracked apart.
import { readStick } from './stick.ts';

export function createControls(canvas: HTMLElement, onTurn: (pixels: number) => void) {
  const pad = document.getElementById('stick')!;
  const knob = pad.firstElementChild as HTMLElement;
  let stick = { x: 0, z: 0, run: false };
  let finger: number | null = null;
  let drag: { id: number; x: number } | null = null;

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
  canvas.addEventListener('pointerdown', (event) => {
    drag = { id: event.pointerId, x: event.clientX };
    capture(canvas, event.pointerId);
  });
  canvas.addEventListener('pointermove', (event) => {
    if (event.pointerId !== drag?.id) return;
    onTurn(event.clientX - drag.x);
    drag.x = event.clientX;
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    pad.addEventListener(type, (event) => { if ((event as PointerEvent).pointerId === finger) release(); });
    canvas.addEventListener(type, (event) => { if ((event as PointerEvent).pointerId === drag?.id) drag = null; });
  }
  addEventListener('blur', () => { release(); drag = null; });

  return { stick: () => stick };
}
