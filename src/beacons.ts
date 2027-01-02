// "Touch me": a bouncing marker and a pulsing ring over everything that has something to show.
import * as THREE from 'three/webgpu';

export interface Beacon {
  /** What it stands on, for taps: a ball around the object and its marker. */
  centre: THREE.Vector3;
  visible(value: boolean): void;
  /** Already opened: it stays, but calms down. */
  seen(): void;
}

const REACH_RADIUS = 1.1;

export function createBeacons() {
  const marker = new THREE.OctahedronGeometry(0.2).scale(1, 1.5, 1);
  const halo = new THREE.TorusGeometry(0.34, 0.03, 6, 24).rotateX(Math.PI / 2);
  const ring = new THREE.RingGeometry(0.75, 0.95, 32).rotateX(-Math.PI / 2);
  const gold = new THREE.MeshBasicNodeMaterial({ color: 0xffd34d, fog: false });
  const glow = new THREE.MeshBasicNodeMaterial({ color: 0xffe9a0, transparent: true, opacity: 0.65, depthWrite: false });
  const all: { group: THREE.Group; tip: THREE.Group; ring: THREE.Mesh; calm: boolean; centre: THREE.Vector3; phase: number }[] = [];
  let elapsed = 0;

  return {
    /** `top` is the height of the marker, `floor` of the ring. */
    add(scene: THREE.Object3D, x: number, z: number, floor: number, top: number): Beacon {
      const group = new THREE.Group();
      const tip = new THREE.Group();
      tip.add(new THREE.Mesh(marker, gold), new THREE.Mesh(halo, glow));
      tip.position.set(x, top, z);
      const flat = new THREE.Mesh(ring, glow);
      flat.position.set(x, floor + 0.06, z);
      group.add(tip, flat);
      scene.add(group);
      const entry = { group, tip, ring: flat, calm: false, centre: new THREE.Vector3(x, (floor + top) / 2, z), phase: all.length };
      all.push(entry);
      return {
        centre: entry.centre,
        visible: (value) => { group.visible = value; },
        seen: () => { entry.calm = true; },
      };
    },
    update(delta: number) {
      elapsed += delta;
      for (const { tip, ring: flat, calm, phase } of all) {
        const beat = elapsed * (calm ? 1.5 : 3.5) + phase;
        const base = tip.userData.y ??= tip.position.y;
        tip.position.y = base + Math.abs(Math.sin(beat)) * (calm ? 0.08 : 0.3);
        tip.rotation.y = elapsed * 2;
        tip.scale.setScalar(calm ? 0.55 : 1 + Math.sin(beat * 2) * 0.12);
        flat.visible = !calm;
        flat.scale.setScalar(1 + ((elapsed * 0.8 + phase * 0.3) % 1) * 0.5);
      }
    },
    /** The beacon a tap's ray passes through, if any. */
    hit(ray: THREE.Ray): THREE.Vector3 | null {
      let best: THREE.Vector3 | null = null;
      let bestDistance = Infinity;
      for (const { group, centre, tip } of all) {
        if (!group.visible) continue;
        const near = [centre, tip.position].some((point) => ray.distanceSqToPoint(point) < REACH_RADIUS ** 2);
        const distance = ray.origin.distanceTo(centre);
        if (near && distance < bestDistance) { best = centre; bestDistance = distance; }
      }
      return best;
    },
  };
}
