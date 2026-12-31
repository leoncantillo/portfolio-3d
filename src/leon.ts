import * as THREE from 'three/webgpu';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import modelUrl from './assets/leon.glb?url';

export const HEIGHT = 1.75;
const CLIPS = { idle: 'Reposo', walk: 'Caminar', run: 'Correr' };
export type Gait = keyof typeof CLIPS;

export async function loadLeon() {
  const { scene: model, animations } = await new GLTFLoader()
    .setMeshoptDecoder(MeshoptDecoder)
    .loadAsync(modelUrl);

  const bounds = new THREE.Box3().setFromObject(model, true);
  const scale = HEIGHT / (bounds.max.y - bounds.min.y);
  model.scale.multiplyScalar(scale);
  model.position.y = -bounds.min.y * scale;
  model.traverse((object) => { if ((object as THREE.Mesh).isMesh) object.castShadow = true; });
  const root = new THREE.Group().add(model);

  const mixer = new THREE.AnimationMixer(model);
  const action = (name: string) => {
    const clip = THREE.AnimationClip.findByName(animations, name);
    if (!clip) throw new Error(`Missing animation "${name}" in leon.glb`);
    return mixer.clipAction(clip);
  };
  const actions = { idle: action(CLIPS.idle), walk: action(CLIPS.walk), run: action(CLIPS.run) };
  let current: Gait = 'idle';
  actions.idle.play();

  return {
    root,
    update(delta: number, gait: Gait) {
      if (gait !== current) {
        actions[gait].reset().fadeIn(0.2).play();
        actions[current].fadeOut(0.2);
        current = gait;
      }
      mixer.update(delta);
    },
  };
}
