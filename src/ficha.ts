// The project sheet: a modal dialog built with textContent only, so project data is never HTML.
import { MEDIA_BASE, englishText, safeHref, type Project } from './projects.ts';
import { createCarousel } from './gallery.ts';
import { language, t } from './i18n.ts';

export function createFicha(dialog: HTMLDialogElement, prompt: HTMLButtonElement, viewer: { open(media: Project['gallery'], start: number): void }, onOpen: () => void) {
  const body = dialog.querySelector<HTMLElement>('#ficha-body')!;
  let near: Project | null = null;
  let disposeCarousel: (() => void) | undefined;

  const text = (tag: string, value: string, className?: string) => {
    const element = document.createElement(tag);
    element.textContent = value;
    if (className) element.className = className;
    return element;
  };
  const list = (title: string, items: string[]) => {
    if (items.length === 0) return [];
    const section = document.createElement('section');
    section.append(text('h3', title));
    const ul = document.createElement('ul');
    items.forEach((item) => ul.append(text('li', item)));
    section.append(ul);
    return [section];
  };

  const fill = (project: Project) => {
    body.replaceChildren();
    const cover = document.createElement('img');
    cover.src = `${MEDIA_BASE}${project.featured.src}`;
    cover.alt = project.featured.alt ?? '';
    cover.className = 'cover';
    body.append(cover, text('h2', project.title), text('p', `${project.completed_at} · ${project.role}`, 'meta'));
    if (language() === 'en' && !englishText(project)) body.append(text('p', t('project.language'), 'meta'));
    body.append(text('p', project.brief_description, 'lead'), text('p', project.complete_description));
    if (project.architecture) body.append(text('p', project.architecture));
    if (project.impact) body.append(text('p', project.impact));
    const tech = document.createElement('p');
    tech.className = 'tags';
    project.tech.forEach(({ label }) => tech.append(text('span', label)));
    body.append(tech);
    disposeCarousel?.();
    if (project.gallery.length > 0) {
      const carousel = createCarousel(project.gallery, (index) => viewer.open(project.gallery, index));
      disposeCarousel = carousel.destroy;
      body.append(carousel.element);
    }
    body.append(...list(t('project.challenges'), project.challenges), ...list(t('project.learnings'), project.learnings));
    const links = document.createElement('p');
    links.className = 'links';
    project.links.forEach((link) => {
      const href = safeHref(link.url);
      if (!href) return;
      const anchor = text('a', link.label ?? href);
      Object.assign(anchor, { href, target: '_blank', rel: 'noopener noreferrer' });
      links.append(anchor);
    });
    body.append(links);
  };

  const open = (project: Project) => {
    fill(project);
    onOpen();
    dialog.showModal();
    dialog.scrollTop = 0;
  };

  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => disposeCarousel?.());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });

  return {
    isOpen: () => dialog.open,
    /** The stand within reach: the prompt shows its project. */
    setNear(project: Project | null) {
      near = project;
      prompt.hidden = !project || dialog.open;
      if (project) prompt.textContent = t('prompt.project', { title: project.title });
    },
    openNear() { if (near && !dialog.open) open(near); },
  };
}
