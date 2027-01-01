// Skill groups: approach one of the cave's monitors and press Enter (or tap) to read it.
import snapshot from './data/skills.json';
import { skillTitle } from './i18n.ts';
import { parseSkills, SKILLS_URL, type SkillGroup } from './skill-data.ts';
import { CAVE_STACKS, nearStack } from './skill-data.ts';
export { CAVE_STACKS, nearStack };

const TIMEOUT_MS = 4000;
export function snapshotSkills(): SkillGroup[] {
  return parseSkills(snapshot);
}

/** Fetches the live skills in the background; calls onLive only if it answers in time and is valid. */
export function refreshSkills(onLive: (groups: SkillGroup[]) => void, fetcher: typeof fetch = fetch) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  fetcher(SKILLS_URL, { signal: controller.signal })
    .then((response) => response.json())
    .then((body) => {
      const live = parseSkills(body);
      if (live.length > 0) onLive(live);
    })
    .catch(() => {
      // Offline or asleep: the snapshot stays.
    })
    .finally(() => clearTimeout(timer));
}

/** The skills dialog: one group at a time, large, carved into a wooden board. Built with textContent only. */
export function createSkillsDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#skills-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  return {
    open(group: SkillGroup) {
      const title = document.createElement('h2');
      title.textContent = skillTitle(group);
      const list = document.createElement('ul');
      group.skills.forEach(({ label }) => {
        const item = document.createElement('li');
        item.textContent = label;
        list.append(item);
      });
      body.replaceChildren(title, list);
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}
