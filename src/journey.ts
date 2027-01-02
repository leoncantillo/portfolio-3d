// The three milestones on the way to the refuge, and the screen that tells each one.
import { t, type Key } from './i18n.ts';
import { MILESTONES } from './refuge-data.ts';

const REACH = 2.2;

/** Index of the milestone within reach of (x, z), or null. */
export function nearMilestone(x: number, z: number): number | null {
  const index = MILESTONES.findIndex(([mx, mz]) => Math.hypot(x - mx, z - mz) < REACH);
  return index < 0 ? null : index;
}

export function createJourneyDialog(dialog: HTMLDialogElement, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#journey-body')!;
  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  const line = (tag: string, value: string) => {
    const element = document.createElement(tag);
    element.textContent = value;
    return element;
  };
  return {
    open(index: number) {
      const stage = (part: string) => t(`stage.${index + 1}.${part}` as Key);
      body.replaceChildren(line('p', `${index + 1}/${MILESTONES.length} · ${stage('when')}`), line('h2', stage('title')), line('p', stage('text')));
      onOpen();
      dialog.showModal();
    },
    isOpen: () => dialog.open,
  };
}
