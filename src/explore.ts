// Explore mode: fly a free camera over the valley while León stays put. For whoever builds the site:
// it opens with ?explore, is never linked from the page, and visitors do not download this file.
// It only looks; it changes nothing on the site. Its texts are in Spanish only, as it is not public UI.
import * as THREE from 'three/webgpu';
import type RAPIER from '@dimforge/rapier3d-compat';
import { PLACES, clampAt, clampPitch, direction, formatPose, groundAhead, parsePose, poseLookingAt,
  type Pose, type Vec3 } from './explore-data.ts';

const STYLE = `
  #explore { position: fixed; z-index: 3; left: 50%; bottom: calc(12px + env(safe-area-inset-bottom)); transform: translateX(-50%);
    display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; align-items: center; width: min(600px, calc(100vw - 24px));
    padding: 8px; box-sizing: border-box; border: 1px solid #83d9ce66; border-radius: 10px; background: #0d1620e6; color: #d9f4ef; font: 13px ui-monospace, Menlo, Consolas, monospace; }
  #explore output { flex-basis: 100%; text-align: center; }
  #explore button, #explore select { min-height: 40px; padding: 0 10px; border: 1px solid #83d9ce66; border-radius: 6px; background: #08111a;
    color: #d9f4ef; font: inherit; cursor: pointer; touch-action: manipulation; }
  #explore button[aria-pressed="true"] { background: #83d9ce; color: #08111a; }
  #explore-aim { position: fixed; left: 50%; top: 50%; width: 10px; height: 10px; margin: -6px; border: 1px solid #fff; border-radius: 50%; box-shadow: 0 0 0 1px #0008; pointer-events: none; }
  .exploring #help, .exploring #project, .exploring #hint { display: none; }
  .walking #explore-aim, .walking #explore > :not([data-toggle]) { display: none; }
  /* Walking, the bottom belongs to the site's own button. */
  .walking #explore { width: auto; bottom: auto; top: calc(12px + env(safe-area-inset-top)); }
  @media (pointer: coarse) { .exploring #stick { bottom: calc(190px + env(safe-area-inset-bottom)); } }
`;

interface Options {
  canvas: HTMLCanvasElement;
  camera: THREE.PerspectiveCamera;
  scene: THREE.Scene;
  physics: RAPIER.World;
  rapier: typeof RAPIER;
  /** Called on going back to walk, with the ground point in view. */
  onWalk: (ground: Vec3, yaw: number) => void;
}

export function createExplorer({ canvas, camera, scene, physics, rapier, onWalk }: Options) {
  let pose: Pose = parsePose(new URLSearchParams(location.search).get('explore')) ?? PLACES[0].pose;
  let active = true;
  let lift = 0;
  let solids: THREE.LineSegments | null = null;
  const fog = scene.fog as THREE.Fog;
  const haze = { near: fog.near, far: fog.far };

  document.head.append(Object.assign(document.createElement('style'), { textContent: STYLE }));
  const aim = Object.assign(document.createElement('div'), { id: 'explore-aim' });
  const panel = Object.assign(document.createElement('div'), { id: 'explore' });
  const readout = document.createElement('output');
  const button = (text: string, onClick?: () => void) => {
    const element = Object.assign(document.createElement('button'), { type: 'button', textContent: text });
    // Keys keep flying the camera after a click.
    if (onClick) element.addEventListener('click', () => { onClick(); element.blur(); });
    panel.append(element);
    return element;
  };
  const places = document.createElement('select');
  places.setAttribute('aria-label', 'Ir a');
  places.append(new Option('Ir a…', ''), ...PLACES.map(({ id, name }) => new Option(name, id)));
  places.addEventListener('change', () => {
    pose = PLACES.find(({ id }) => id === places.value)?.pose ?? pose;
    places.value = '';
    places.blur();
  });
  panel.append(readout, places);

  for (const [text, label, way] of [['▲', 'Subir', 1], ['▼', 'Bajar', -1]] as const) {
    const hold = button(text);
    hold.setAttribute('aria-label', label);
    hold.addEventListener('pointerdown', () => { lift = way; });
    for (const type of ['pointerup', 'pointercancel', 'pointerleave']) hold.addEventListener(type, () => { lift = 0; });
    hold.addEventListener('contextmenu', (event) => event.preventDefault());
  }

  /** Outlines every solid shape except the terrain, over everything else. */
  const showSolids = (on: boolean) => {
    if (solids) {
      solids.removeFromParent();
      solids.geometry.dispose();
      (solids.material as THREE.Material).dispose();
      solids = null;
    }
    if (on) {
      const { vertices } = physics.debugRender(undefined, (collider) => collider.shapeType() !== rapier.ShapeType.TriMesh);
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.BufferAttribute(vertices.slice(), 3));
      solids = new THREE.LineSegments(geometry,
        new THREE.LineBasicNodeMaterial({ color: 0xff3df2, depthTest: false, transparent: true, fog: false }));
      solids.renderOrder = 10;
      solids.frustumCulled = false;
      scene.add(solids);
    }
    solid.setAttribute('aria-pressed', String(on));
  };
  const solid = button('Colisiones', () => showSolids(!solids));
  solid.setAttribute('aria-pressed', 'false');

  const link = button('Copiar enlace', async () => {
    const url = new URL(location.href);
    url.searchParams.set('explore', formatPose(pose));
    // Commas are legal in a query; keeping them makes the link readable.
    const text = url.href.replaceAll('%2C', ',');
    history.replaceState(null, '', text);
    try {
      await navigator.clipboard.writeText(text);
      link.textContent = '¡Copiado!';
    } catch {
      link.textContent = 'En la dirección';
    }
    setTimeout(() => { link.textContent = 'Copiar enlace'; }, 1800);
  });

  const setActive = (on: boolean) => {
    active = on;
    lift = 0;
    document.body.classList.toggle('exploring', on);
    document.body.classList.toggle('walking', !on);
    toggle.textContent = on ? 'Caminar aquí' : 'Explorar';
    // From high up, the usual haze would hide the valley.
    Object.assign(fog, on ? { near: 250, far: 600 } : haze);
    if (on) {
      const eye = camera.position;
      const ahead = camera.getWorldDirection(new THREE.Vector3());
      pose = poseLookingAt(clampAt([eye.x, eye.y, eye.z]), [eye.x + ahead.x, eye.y + ahead.y, eye.z + ahead.z]);
    } else {
      showSolids(false);
      onWalk(groundAhead(pose), pose.yaw);
    }
  };
  const toggle = button('Caminar aquí', () => setActive(!active));
  toggle.dataset.toggle = '';
  const first = pose;
  document.body.append(aim, panel);
  setActive(true);
  pose = first;

  // Drag looks around, by the angle the finger covers on screen. Zoom gestures move forward and back.
  const fingers = new Map<number, [number, number]>();
  canvas.addEventListener('pointerdown', (event) => fingers.set(event.pointerId, [event.clientX, event.clientY]));
  canvas.addEventListener('pointermove', (event) => {
    const last = fingers.get(event.pointerId);
    if (!last) return;
    fingers.set(event.pointerId, [event.clientX, event.clientY]);
    if (!active || fingers.size > 1) return;
    const perPixel = THREE.MathUtils.degToRad(camera.fov) / innerHeight;
    pose = { ...pose, yaw: pose.yaw - (event.clientX - last[0]) * perPixel,
      pitch: clampPitch(pose.pitch - (event.clientY - last[1]) * perPixel) };
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) {
    canvas.addEventListener(type, (event) => fingers.delete(event.pointerId));
  }
  addEventListener('blur', () => { fingers.clear(); lift = 0; });

  /** Higher up, everything is further away: move faster. */
  const pace = () => 5 + pose.at[1] * 0.5;
  const shift = (x: number, y: number, z: number) => {
    pose = { ...pose, at: clampAt([pose.at[0] + x, pose.at[1] + y, pose.at[2] + z]) };
  };

  return {
    active: () => active,
    /** For scripts: put the camera at a point, looking at another. */
    look: (...n: [number, number, number, number, number, number]) => {
      pose = poseLookingAt(clampAt([n[0], n[1], n[2]]), [n[3], n[4], n[5]]);
    },
    solids: showSolids,
    /** factor below 1 goes forward, as in the walking camera's zoom. */
    zoom(factor: number) {
      const step = -Math.log(factor) * pace() * 2;
      const [x, y, z] = direction(pose);
      shift(x * step, y * step, z * step);
    },
    /** Moves and aims the camera; returns the ground point in view and the direction it faces. */
    update(delta: number, held: (...codes: string[]) => number, stick: { x: number; z: number; run: boolean }) {
      const speed = pace() * (stick.run || held('ShiftLeft', 'ShiftRight') ? 3 : 1) * delta;
      const side = held('KeyD', 'ArrowRight') - held('KeyA', 'ArrowLeft') || stick.x;
      const back = held('KeyS', 'ArrowDown') - held('KeyW', 'ArrowUp') || stick.z;
      const up = held('KeyE', 'Space') - held('KeyQ') || lift;
      const [sin, cos] = [Math.sin(pose.yaw), Math.cos(pose.yaw)];
      if (side || back || up) shift((side * cos + back * sin) * speed, up * speed, (back * cos - side * sin) * speed);

      const ahead = direction(pose);
      camera.position.fromArray(pose.at);
      camera.rotation.set(pose.pitch, pose.yaw, 0, 'YXZ');
      const ground = groundAhead(pose);
      readout.value = `suelo x ${ground[0].toFixed(1)}  z ${ground[2].toFixed(1)} · cámara ${pose.at.map((n) => n.toFixed(1)).join(', ')}`;
      return { ground, facing: Math.atan2(ahead[0], ahead[2]) };
    },
  };
}
