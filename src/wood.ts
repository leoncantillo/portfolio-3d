// Carved wood on a canvas: grain and engraved lettering. Canvas only, so Node can import it.
import type RAPIER from '@dimforge/rapier3d-compat';
/** Carved wood: grain lines and a dark engraved letter with a light edge, so text looks cut into the board. */
export function drawWood(context: CanvasRenderingContext2D, width: number, height: number) {
  const base = context.createLinearGradient(0, 0, width, height);
  base.addColorStop(0, '#b98a5a');
  base.addColorStop(1, '#9c6f43');
  context.fillStyle = base;
  context.fillRect(0, 0, width, height);
  for (let line = 0; line < 60; line++) {
    const y0 = (line / 60) * height + ((line * 37) % 13);
    context.strokeStyle = line % 3 ? 'rgba(70,40,18,0.12)' : 'rgba(255,220,170,0.10)';
    context.lineWidth = 1 + (line % 4);
    context.beginPath();
    for (let x = 0; x <= width; x += 16) {
      const y = y0 + Math.sin(x / 70 + line) * 5;
      if (x === 0) context.moveTo(x, y); else context.lineTo(x, y);
    }
    context.stroke();
  }
}

/** Text cut into wood: a light edge below and a dark engraved fill. */
export function carve(context: CanvasRenderingContext2D, text: string, x: number, y: number) {
  context.fillStyle = 'rgba(255,225,180,0.55)';
  context.fillText(text, x, y + 2);
  context.fillStyle = '#3a2413';
  context.fillText(text, x, y);
}

/** A solid post: the player cannot walk through it. Cylinders need no rotation. */
export function addPostCollider(physics: RAPIER.World, rapier: typeof RAPIER, x: number, y: number, z: number, halfHeight: number, radius: number) {
  physics.createCollider(rapier.ColliderDesc.cylinder(halfHeight, radius).setTranslation(x, y + halfHeight, z));
}
