import * as THREE from 'three/webgpu';
import RAPIER from '@dimforge/rapier3d-compat';
import { buildScenery } from './scenery.ts';
import { HEIGHT, loadLeon, type Gait } from './leon.ts';
import { createEnvironment } from './environment.ts';
import { createGrass } from './grass.ts';
import { loadPlaza } from './plaza.ts';
import { createControls } from './touch.ts';
import { createMinimap } from './minimap.ts';
import { focus } from './toon.ts';
import { KIOSK_SPOT, PLAZA } from './layout.ts';
import { refreshProjects, snapshotProjects } from './projects.ts';
import { createStands } from './stands.ts';
import { loadWorkshop } from './workshop.ts';
import { createFicha } from './ficha.ts';
import { createViewer } from './gallery.ts';
import { createSkillsDialog, refreshSkills, snapshotSkills } from './skills.ts';
import { loadCave } from './cave.ts';
import { createBeacons } from './beacons.ts';
import { createJourneyDialog, nearMilestone } from './journey.ts';
import { MILESTONES } from './refuge-data.ts';
import { STANDS } from './layout.ts';
import { loadCaveRoom } from './cave-room.ts';
import { nearDesk } from './cave-room-data.ts';
import { loadDock } from './dock.ts';
import { loadRefuge } from './refuge.ts';
import { PITCH, follow, look, type View } from './follow.ts';
import { CAVE_TURN, DOOR_SPOT, SWEEP_CLEAR, byDoor, inSweep, nearDoor, toLocal, toWorld } from './cave-data.ts';
import { cameraReach } from './camera-reach.ts';
import { createContactDialog, createContactBoard } from './contact.ts';
import { CONTACT_AT, nearContact } from './contact-data.ts';
import { createAboutBoard, createAboutDialog } from './about.ts';
import { loadPark } from './park.ts';
import { ABOUT_AT, nearAbout } from './about-data.ts';
import { readSettings, setLanguage, t, translatePage, type Key } from './i18n.ts';
import { createSettingsDialog } from './settings.ts';
import { createBoot } from './boot.ts';
import { createIntro } from './intro.ts';
import { WATER_LEVEL, groundHeight, height, isBlocked, zoneAt } from './world.ts';

const SPEED = { walk: 2.6, run: 6.5 };
const params = new URLSearchParams(location.search);
const zoneLabel = document.getElementById('zone')!;
// Language and time of day come from the settings at the plaza's PC.
const saved = readSettings();
setLanguage(saved.language);
translatePage();
// Physics, renderer, workshop, park, cave, plaza and León.
const boot = createBoot(9);
document.getElementById('boot-retry')!.addEventListener('click', () => location.reload());
let manualHour: number | null = saved.hour;
// ?hour=18.5 shows any time of day; otherwise the visitor's own clock.
const fixedHour = params.get('hour');
const clockHour = () => new Date().getHours() + new Date().getMinutes() / 60;
const hourNow = () => (fixedHour !== null ? Number(fixedHour) : manualHour ?? clockHour());

async function start() {
  await RAPIER.init();
  boot.step();
  // Phones: fewer pixels and a smaller shadow map.
  const touch = matchMedia('(pointer: coarse)').matches;
  document.getElementById('help')!.textContent = t(touch ? 'help.touch' : 'help.keys');
  const renderer = new THREE.WebGPURenderer({ antialias: true, forceWebGL: !params.has('webgpu') });
  renderer.setPixelRatio(Math.min(devicePixelRatio, touch ? 1.5 : 2));
  renderer.setSize(innerWidth, innerHeight);
  renderer.shadowMap.enabled = true;
  await renderer.init();
  boot.step();
  document.body.append(renderer.domElement);

  const scene = new THREE.Scene();
  const environment = createEnvironment(scene, touch ? 1024 : 2048,
    PLAZA.filter((item) => item.model === 'Lantern').map((item) => item.at));

  const physics = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  const forest = buildScenery(scene, physics, RAPIER);
  const stands = createStands(scene, height);
  stands.useFigures(await loadWorkshop(scene, physics, RAPIER));
  boot.step();
  await loadPark(scene, physics, RAPIER);
  boot.step();
  const cave = await loadCave(scene, physics, RAPIER);
  boot.step();
  const updateDock = await loadDock(scene, physics, RAPIER);
  boot.step();
  const updateRefuge = await loadRefuge(scene, physics, RAPIER);
  boot.step();
  const updatePlaza = await loadPlaza(scene, physics, RAPIER, forest);
  boot.step();
  const grass = createGrass(scene);

  const radius = 0.35;
  const half = HEIGHT / 2 - radius;
  // ?x=&z= spawns anywhere, to review a zone without walking there.
  let spawn = { x: Number(params.get('x') ?? 0), z: Number(params.get('z') ?? 2) };
  if (isBlocked(spawn.x, spawn.z)) spawn = { x: 0, z: 2 };
  const collider = physics.createCollider(RAPIER.ColliderDesc.capsule(half, radius)
    .setTranslation(spawn.x, groundHeight(spawn.x, spawn.z) + HEIGHT / 2 + 0.05, spawn.z));
  const controller = physics.createCharacterController(0.02);
  controller.enableAutostep(0.4, 0.2, false);
  controller.enableSnapToGround(0.5);
  physics.step();

  const leon = await loadLeon();
  boot.step();
  scene.add(leon.root);
  leon.root.position.set(spawn.x, groundHeight(spawn.x, spawn.z), spawn.z);

  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 300);
  const resize = () => {
    camera.aspect = innerWidth / innerHeight;
    // Upright screens get a taller view so the sides are not cut off.
    camera.fov = THREE.MathUtils.clamp(45 / Math.sqrt(Math.min(1, camera.aspect)), 45, 66);
    camera.updateProjectionMatrix();
    renderer.setSize(innerWidth, innerHeight);
  };
  addEventListener('resize', resize);
  resize();

  const keys = new Set<string>();
  addEventListener('keydown', (event) => keys.add(event.code));
  addEventListener('keyup', (event) => keys.delete(event.code));
  addEventListener('blur', () => keys.clear());
  const view: View = { yaw: Number(params.get('yaw') ?? 0), pitch: PITCH.rest, idle: 9 };
  // ?explore: a free camera for whoever builds the site (explore.ts). Visitors never load it.
  let explorer: ReturnType<typeof import('./explore.ts').createExplorer> | undefined;
  // The player's zoom: camera distance factor.
  let wanted = 1;
  let distance = 1;
  const controls = createControls(renderer.domElement, (dx, dy) => look(view, dx, dy),
    (factor) => {
      if (explorer?.active()) explorer.zoom(factor);
      else wanted = THREE.MathUtils.clamp(wanted * factor, 0.55, 1.6);
    }, (x, y) => tap(x, y));
  const minimap = createMinimap(() => { keys.clear(); controls.reset(); });
  const viewer = createViewer(document.getElementById('viewer') as HTMLDialogElement);
  const ficha = createFicha(document.getElementById('ficha') as HTMLDialogElement,
    document.getElementById('project') as HTMLButtonElement, viewer, () => { keys.clear(); controls.reset(); });
  let projectsNow = snapshotProjects();
  stands.show(projectsNow);
  refreshProjects((live) => {
    projectsNow = live;
    stands.show(live);
  });
  const skillsDialog = createSkillsDialog(document.getElementById('skills') as HTMLDialogElement,
    () => { keys.clear(); controls.reset(); });
  let skillsNow = snapshotSkills();
  // The room inside the cave, fetched behind the village; without it the door just shows the skills.
  let room: Awaited<ReturnType<typeof loadCaveRoom>> | undefined;
  const roomReady = loadCaveRoom().then((loaded) => {
    loaded.show(skillsNow);
    return (room = loaded);
  }).catch((error) => { console.warn(error); return undefined; });
  let inside = false;
  let crossing = false;
  refreshSkills((live) => { skillsNow = live; room?.show(live); });
  createContactBoard(scene, groundHeight, physics, RAPIER);
  const contact = createContactDialog(document.getElementById('tower') as HTMLDialogElement,
    () => { keys.clear(); controls.reset(); });
  let nearCave = false;
  let opening = false;
  let nearContactNow = false;
  createAboutBoard(scene, height, physics, RAPIER);
  const lake = createAboutDialog(document.getElementById('lake') as HTMLDialogElement,
    () => { keys.clear(); controls.reset(); });
  let nearAboutNow = false;
  const settings = createSettingsDialog(document.getElementById('settings') as HTMLDialogElement,
    () => { keys.clear(); controls.reset(); }, (hour) => { manualHour = hour; });
  let nearSettingsNow = false;
  // The idea fountain gives a different tip on each visit.
  const fountain = PLAZA.find((item) => item.model === 'Fountain')!.at;
  const hint = document.getElementById('hint')!;
  let atFountain = false;
  let hintTimers: number[] = [];
  let lastTip = -1;
  const say = (text: string, ms = 7000) => {
    hintTimers.forEach((timer) => window.clearTimeout(timer));
    document.getElementById('hint-text')!.textContent = text;
    hint.hidden = false;
    hint.classList.remove('fade');
    hintTimers = [window.setTimeout(() => hint.classList.add('fade'), ms), window.setTimeout(() => { hint.hidden = true; }, ms + 900)];
  };
  const TIPS: Key[] = [touch ? 'tip.move.touch' : 'tip.move.keys', 'tip.look', 'tip.marks', 'tip.projects', 'tip.skills',
    'tip.about', 'tip.contact', 'tip.settings', 'tip.river'];
  const nextTip = () => {
    // Any tip but the last one shown.
    lastTip = (lastTip + 1 + Math.floor(Math.random() * (TIPS.length - 1))) % TIPS.length;
    say(t(TIPS[lastTip]));
  };
  const journey = createJourneyDialog(document.getElementById('journey') as HTMLDialogElement,
    () => { keys.clear(); controls.reset(); });
  let nearStage: number | null = null;
  let nearFountain = false;

  // "Touch me" markers over everything that opens something.
  const beacons = createBeacons();
  const beaconAt = (x: number, z: number, above: number, floor = groundHeight(x, z)) => beacons.add(scene, x, z, floor, floor + above);
  const standMarks = STANDS.map(([x, z]) => beaconAt(x, z, 2.75));
  const doorMark = beaconAt(...toWorld(0, 1.1), 3);
  const fountainMark = beaconAt(...fountain, 3.35);
  const kioskMark = beaconAt(...PLAZA.find((item) => item.model === 'Kiosk')!.at, 4);
  const aboutMark = beaconAt(...ABOUT_AT, 2.5);
  const contactMark = beaconAt(...CONTACT_AT, 2.5);
  const stageMarks = MILESTONES.map(([x, z]) => beaconAt(x, z, 1.85));
  /** Fades to dark, changes place, and fades back. */
  const cross = async (change: () => void | Promise<void>) => {
    if (crossing) return;
    crossing = true;
    const veil = document.getElementById('veil')!;
    veil.classList.add('on');
    await new Promise((done) => setTimeout(done, 300));
    await change();
    keys.clear();
    controls.reset();
    veil.classList.remove('on');
    crossing = false;
  };
  const enterCave = () => cross(async () => {
    await roomReady;
    if (!room) return skillsDialog.open(skillsNow);
    inside = true;
    doorMark.seen();
    room.enter(leon.root);
    Object.assign(view, { yaw: 0, pitch: PITCH.rest, idle: 9 });
    document.body.classList.add('inside');
    zoneLabel.textContent = t('zone.cave');
    document.getElementById('project')!.hidden = true;
  });
  const leaveCave = () => cross(() => {
    inside = false;
    document.body.classList.remove('inside');
    scene.add(leon.root);
    // Back at the door, coming out towards the visitor: behind him there is only mountain.
    const [x, z] = DOOR_SPOT;
    const out = CAVE_TURN;
    collider.setTranslation({ x, y: groundHeight(x, z) + HEIGHT / 2 + 0.05, z });
    leon.root.rotation.y = out;
    Object.assign(view, { yaw: out, pitch: PITCH.rest, idle: 9 });
    fall = 0;
    first = true;
    opening = false;
    nearCave = false;
  });
  // Enter and the prompt button do the same thing: open whatever is in reach.
  const interact = () => {
    if (explorer?.active() || crossing) return;
    if (inside) {
      if (nearDesk(...room!.at())) skillsDialog.open(skillsNow);
      else void leaveCave();
    } else if (nearCave && !cave.isOpen()) opening = true;
    else if (nearCave) void enterCave();
    else if (nearContactNow) { contactMark.seen(); contact.open(); }
    else if (nearAboutNow) { aboutMark.seen(); lake.open(projectsNow); }
    else if (nearSettingsNow) { kioskMark.seen(); settings.open(); }
    else if (nearStage !== null) { stageMarks[nearStage].seen(); journey.open(nearStage); }
    else if (nearFountain) { fountainMark.seen(); nextTip(); }
    else {
      const stand = stands.nearest(collider.translation().x, collider.translation().z);
      if (stand !== null) standMarks[stand].seen();
      ficha.openNear();
    }
  };
  addEventListener('keydown', (event) => {
    // A focused control keeps its own Enter.
    if (event.code !== 'Enter' || event.repeat || (event.target as Element).closest('button, a, input, select, dialog')) return;
    // Otherwise the same keystroke presses the close button of the dialog it just opened.
    event.preventDefault();
    interact();
  });
  document.getElementById('project')!.addEventListener('click', interact);
  const ray = new THREE.Raycaster();
  /** Tapping a marked thing opens it; from too far it says so. */
  const tap = (x: number, y: number) => {
    if (explorer?.active() || crossing) return;
    ray.setFromCamera(new THREE.Vector2((x / innerWidth) * 2 - 1, 1 - (y / innerHeight) * 2), camera);
    if (inside) {
      // The monitors open from anywhere in the room.
      if (room?.tapped(ray)) skillsDialog.open(skillsNow);
      return;
    }
    const marked = beacons.hit(ray.ray);
    if (!marked) return;
    const at = collider.translation();
    if (Math.hypot(at.x - marked.x, at.z - marked.z) > 3.2) say(t('tip.far'), 1800);
    else interact();
  };
  const help = document.getElementById('help')!;
  const close = params.has('zoom');
  if (import.meta.env.DEV) {
    // Lets a script walk León along the paths with the real colliders.
    Object.assign(window, { village: { position: () => collider.translation(), face: (angle: number) => (view.yaw = angle) } });
  }
  const pressed = (...codes: string[]) => (codes.some((code) => keys.has(code)) ? 1 : 0);

  if (params.has('explore')) {
    const { createExplorer } = await import('./explore.ts');
    explorer = createExplorer({
      canvas: renderer.domElement, camera, scene, physics, rapier: RAPIER,
      onWalk: ([x, , z], facing) => {
        keys.clear();
        view.yaw = facing;
        first = true;
        fall = 0;
        // Water and the far side of the mountains are out of bounds: León stays where he was.
        if (!isBlocked(x, z)) collider.setTranslation({ x, y: groundHeight(x, z) + HEIGHT / 2 + 0.05, z });
      },
    });
    Object.assign(window, { explorer });
  }

  const timer = new THREE.Timer();
  const move = new THREE.Vector3();
  const target = new THREE.Vector3();
  const eye = new THREE.Vector3();
  let rise = 0;
  // The camera rises for a moment on arriving at a zone, then comes back down.
  let zoneId = zoneAt(spawn.x, spawn.z)?.id;
  let sinceArrival = Infinity;
  let fall = 0;
  let first = true;
  // Review links (?explore, ?x=…) go straight in.
  const intro = createIntro(environment.reveal, spawn, ['explore', 'x', 'walk', 'zoom', 'skip'].some((key) => params.has(key)));
  let waiting = true;
  // The loading screen leaves once there is a picture behind it.
  const draw = () => {
    renderer.render(scene, camera);
    if (waiting) boot.done();
    waiting = false;
  };
  renderer.setAnimationLoop((time) => {
    timer.update(time);
    const delta = Math.min(timer.getDelta(), 0.05);
    if (explorer?.active()) {
      const { ground: [x, y, z], facing } = explorer.update(delta, pressed, controls.stick());
      // Nothing stands between the camera and León now, so nothing should dissolve.
      focus.value.copy(camera.position);
      focus.value.y += 0.01;
      const zone = zoneAt(x, z)?.id;
      zoneLabel.textContent = t((zone ? `zone.${zone}` : 'zone.default') as Key);
      minimap.update(x, z, facing, zone);
      leon.update(delta, 'idle');
      environment.update(delta, { x, y, z }, hourNow());
      updatePlaza(delta);
      cave.update(delta);
      updateDock(delta);
      updateRefuge(delta);
      stands.update(delta);
      draw();
      return;
    }
    const turning = pressed('KeyQ') - pressed('KeyE');
    if (turning) look(view, -turning * 360 * delta, 0);

    if (inside && room) {
      move.set(pressed('KeyD', 'ArrowRight') - pressed('KeyA', 'ArrowLeft'), 0,
        pressed('KeyS', 'ArrowDown') - pressed('KeyW', 'ArrowUp'));
      const push = controls.stick();
      if (move.lengthSq() === 0) move.set(push.x, 0, push.z);
      if (skillsDialog.isOpen() || settings.isOpen() || crossing) move.set(0, 0, 0);
      const pace: Gait = move.lengthSq() === 0 ? 'idle' : push.run || pressed('ShiftLeft', 'ShiftRight') ? 'run' : 'walk';
      view.yaw = THREE.MathUtils.clamp(view.yaw, -0.35, 0.35);
      if (pace !== 'idle') {
        if (touch) help.hidden = true;
        move.normalize().applyAxisAngle(THREE.Object3D.DEFAULT_UP, view.yaw);
        const heading = Math.atan2(move.x, move.z);
        const turn = Math.atan2(Math.sin(heading - leon.root.rotation.y), Math.cos(heading - leon.root.rotation.y));
        leon.root.rotation.y += turn * Math.min(1, delta * 12);
        move.multiplyScalar(SPEED[pace] * delta);
      }
      room.update(delta, leon.root, move, camera, view.yaw, wanted);
      leon.update(delta, pace);
      const button = document.getElementById('project') as HTMLButtonElement;
      button.hidden = skillsDialog.isOpen();
      button.textContent = t(nearDesk(...room.at()) ? 'prompt.skills' : 'prompt.leave');
      focus.value.copy(camera.position);
      focus.value.y += 0.01;
      renderer.render(room.scene, camera);
      return;
    }

    move.set(pressed('KeyD', 'ArrowRight') - pressed('KeyA', 'ArrowLeft'), 0,
      pressed('KeyS', 'ArrowDown') - pressed('KeyW', 'ArrowUp'));
    const stick = controls.stick();
    if (move.lengthSq() === 0) move.set(stick.x, 0, stick.z);
    if (journey.isOpen() || minimap.isOpen() || ficha.isOpen() || skillsDialog.isOpen() || contact.isOpen() || lake.isOpen() || settings.isOpen() || !intro.started()) move.set(0, 0, 0);
    // Asked to open the door from inside its sweep: León steps back, then the leaves move.
    if (opening) {
      const { x, z } = collider.translation();
      if (inSweep(x, z)) {
        const [wx, wz] = toWorld(toLocal(x, z)[0], SWEEP_CLEAR);
        move.set(wx - x, 0, wz - z).applyAxisAngle(THREE.Object3D.DEFAULT_UP, -view.yaw);
      } else {
        opening = false;
        cave.setOpen(true);
      }
    }
    const gait: Gait = move.lengthSq() === 0 ? 'idle'
      : stick.run || pressed('ShiftLeft', 'ShiftRight') ? 'run' : 'walk';
    if (gait !== 'idle') {
      if (touch) help.hidden = true;
      move.normalize().applyAxisAngle(THREE.Object3D.DEFAULT_UP, view.yaw);
      const heading = Math.atan2(move.x, move.z);
      const turn = Math.atan2(Math.sin(heading - leon.root.rotation.y), Math.cos(heading - leon.root.rotation.y));
      leon.root.rotation.y += turn * Math.min(1, delta * 12);
      // Wading is slower.
      const { x: wx, z: wz } = collider.translation();
      move.multiplyScalar(SPEED[gait] * delta * (groundHeight(wx, wz) < WATER_LEVEL ? 0.65 : 1));
    }
    // Stepping back from the door is not the visitor walking: the view stays.
    follow(view, gait === 'idle' || opening ? null : Math.atan2(move.x, move.z), controls.looking(), delta);

    const at = collider.translation();
    if (isBlocked(at.x + move.x, at.z)) move.x = 0;
    if (isBlocked(at.x, at.z + move.z)) move.z = 0;
    fall = controller.computedGrounded() ? 0 : fall - 9.81 * delta;
    controller.computeColliderMovement(collider, { x: move.x, y: (fall - 1) * delta, z: move.z });
    const moved = controller.computedMovement();
    const next = { x: at.x + moved.x, y: at.y + moved.y, z: at.z + moved.z };
    // Sliding along a collider can end somewhere the requested move did not.
    if (isBlocked(next.x, next.z)) Object.assign(next, { x: at.x, z: at.z });
    collider.setTranslation(next);
    physics.step();

    leon.root.position.set(next.x, next.y - HEIGHT / 2, next.z);
    leon.update(delta, gait);
    minimap.update(next.x, next.z, leon.root.rotation.y, zoneAt(next.x, next.z)?.id);
    const near = stands.nearest(next.x, next.z);
    standMarks.forEach((mark, i) => mark.visible(Boolean(projectsNow[i])));
    ficha.setNear(near === null ? null : projectsNow[near] ?? null);
    nearCave = near === null && !skillsDialog.isOpen() && nearDoor(next.x, next.z);
    // The door swings shut once León walks away.
    if (!skillsDialog.isOpen() && !byDoor(next.x, next.z)) {
      opening = false;
      cave.setOpen(false);
    }
    nearContactNow = near === null && !nearCave && !contact.isOpen() && nearContact(next.x, next.z);
    const prompt = document.getElementById('project') as HTMLButtonElement;
    if (nearCave) {
      prompt.hidden = false;
      prompt.textContent = t(cave.isOpen() ? 'prompt.enter' : 'prompt.door');
    } else if (nearContactNow) {
      prompt.hidden = false;
      prompt.textContent = t('prompt.contact');
    }
    nearAboutNow = !nearContactNow && !nearCave && near === null && !lake.isOpen() && nearAbout(next.x, next.z);
    if (nearAboutNow) {
      prompt.hidden = false;
      prompt.textContent = t('prompt.about');
    }

    // A tip on each arrival at the fountain (leaving it re-arms it).
    const fountainDistance = Math.hypot(next.x - fountain[0], next.z - fountain[1]);
    if (fountainDistance > 6) atFountain = false;
    if (!atFountain && fountainDistance < 3.4 && intro.started()) {
      atFountain = true;
      fountainMark.seen();
      nextTip();
    }
    // The PC at the plaza's kiosk.
    nearSettingsNow = near === null && !nearCave && !nearContactNow && !nearAboutNow && !settings.isOpen()
      && Math.hypot(next.x - KIOSK_SPOT[0], next.z - KIOSK_SPOT[1]) < 2.4;
    if (nearSettingsNow) {
      prompt.hidden = false;
      prompt.textContent = t('prompt.settings');
    }
    const free = near === null && !nearCave && !nearContactNow && !nearAboutNow && !nearSettingsNow;
    nearStage = free && !journey.isOpen() ? nearMilestone(next.x, next.z) : null;
    nearFountain = free && nearStage === null && fountainDistance < 3.4;
    if (nearStage !== null) {
      prompt.hidden = false;
      prompt.textContent = t('prompt.stage');
    }
    const zone = zoneAt(next.x, next.z);
    zoneLabel.textContent = zone ? t(`zone.${zone.id}` as Key) : t('zone.default');
    if (zone && zone.id !== zoneId) sinceArrival = 0;
    zoneId = zone?.id;
    sinceArrival += delta;
    rise = THREE.MathUtils.damp(rise, sinceArrival < 3 ? 1 : 0, 1.6, delta);
    target.set(next.x, next.y + 0.5, next.z);
    distance = THREE.MathUtils.damp(distance, wanted, 10, delta);
    const orbit = (7 + rise * 6.4) * distance * (0.75 + 0.25 * intro.update(delta));
    // The camera never goes under León's waist: below that it is the gaze that rises.
    const elevation = Math.max(view.pitch + rise * 0.25, 0.08);
    eye.set(0, Math.sin(elevation) * orbit, Math.cos(elevation) * orbit)
      .applyAxisAngle(THREE.Object3D.DEFAULT_UP, view.yaw).add(target);
    // Gentle rises lift the camera; a slope that towers over León pulls it closer instead.
    const under = height(eye.x, eye.z);
    if (under < target.y + 1.5) eye.y = Math.max(eye.y, under + 1);
    if (close) eye.set(0, 0.4, 2.6).applyAxisAngle(THREE.Object3D.DEFAULT_UP, view.yaw).add(target);
    // The mountain must not come between the camera and León.
    if (!close) eye.lerpVectors(target, eye, cameraReach(target, eye));
    camera.position.lerp(eye, first ? 1 : 1 - Math.exp(-8 * delta));
    first = false;
    // Looking a little over his head leaves room for the horizon.
    const raise = close ? 0 : 0.8 + Math.tan(Math.max(0, 0.08 - view.pitch)) * orbit;
    camera.lookAt(target.x, target.y + raise, target.z);
    focus.value.copy(target);
    grass.update(delta, next.x, next.z);
    environment.update(delta, next, hourNow());
    beacons.update(delta);
    updatePlaza(delta);
    cave.update(delta);
    updateDock(delta);
    updateRefuge(delta);
    stands.update(delta);
    draw();
  });
}

start().catch((error) => {
  console.error(error);
  boot.fail();
});
