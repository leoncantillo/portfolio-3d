// Skill groups: approach the cave's door and press Enter (or tap) to read them.
import snapshot from './data/skills.json';
import { skillTitle, t } from './i18n.ts';
import { parseSkills, SKILLS_URL, type SkillGroup } from './skill-data.ts';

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

/** The skills dialog: every group, carved into a wooden board. Built with textContent only. */
export function createSkillsDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#skills-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  const heading = (tag: string, value: string) => {
    const element = document.createElement(tag);
    element.textContent = value;
    return element;
  };
  return {
    open(groups: SkillGroup[]) {
      // One window per group, like the monitors they are read from.
      const sections = groups.map((group) => {
        const panel = document.createElement('section');
        const list = document.createElement('ul');
        list.append(...group.skills.map(({ label }) => heading('li', label)));
        panel.append(heading('h3', skillTitle(group)), list);
        return panel;
      });
      body.replaceChildren(heading('h2', t('skills.title')), ...sections);
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}
