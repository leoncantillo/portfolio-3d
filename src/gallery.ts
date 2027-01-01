// Carousel and full-screen viewer for a project's gallery, after the portfolio site:
// auto-advance every 5 s, paused while hovered or focused; click to zoom 2×; arrows, Esc and thumbnails.
import { t } from './i18n.ts';
import { MEDIA_BASE, type Media } from './project-data.ts';

const INTERVAL_MS = 5000;
const SWIPE_PX = 40;

export function wrapIndex(index: number, length: number) {
  return ((index % length) + length) % length;
}

const sourceOf = (media: Media) => `${MEDIA_BASE}${media.src}`;

export function createViewer(dialog: HTMLDialogElement) {
  const image = dialog.querySelector<HTMLImageElement>('.stage img')!;
  const thumbs = dialog.querySelector<HTMLElement>('.thumbs')!;
  let list: Media[] = [];
  let index = 0;
  let zoomed = false;

  const show = (next: number) => {
    index = wrapIndex(next, list.length);
    zoomed = false;
    image.style.transform = '';
    image.src = sourceOf(list[index]);
    image.alt = list[index].alt ?? '';
    [...thumbs.children].forEach((button, i) => button.setAttribute('aria-current', String(i === index)));
  };
  const onKey = (event: KeyboardEvent) => {
    if (event.key === 'ArrowRight') show(index + 1);
    if (event.key === 'ArrowLeft') show(index - 1);
  };

  dialog.querySelector('.close')!.addEventListener('click', () => dialog.close());
  dialog.querySelector('.prev')!.addEventListener('click', () => show(index - 1));
  dialog.querySelector('.next')!.addEventListener('click', () => show(index + 1));
  image.addEventListener('click', (event) => {
    zoomed = !zoomed;
    const box = image.getBoundingClientRect();
    image.style.transformOrigin = `${((event.clientX - box.left) / box.width) * 100}% ${((event.clientY - box.top) / box.height) * 100}%`;
    image.style.transform = zoomed ? 'scale(2)' : '';
  });
  dialog.addEventListener('close', () => removeEventListener('keydown', onKey));

  return {
    open(media: Media[], start: number) {
      list = media;
      thumbs.replaceChildren(...media.map((item, i) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.setAttribute('aria-label', t('gallery.show', { number: i + 1 }));
        const preview = document.createElement('img');
        preview.src = sourceOf(item);
        preview.alt = '';
        button.append(preview);
        button.addEventListener('click', () => show(i));
        return button;
      }));
      show(start);
      dialog.showModal();
      addEventListener('keydown', onKey);
    },
  };
}

export function createCarousel(media: Media[], openAt: (index: number) => void) {
  const root = document.createElement('div');
  root.className = 'carousel';
  const track = document.createElement('div');
  track.className = 'carousel__track';
  let swiped = false;
  let startX: number | null = null;
  let index = 0;
  let paused = false;

  media.forEach((item, i) => {
    const slide = document.createElement('div');
    slide.className = 'carousel__slide';
    const image = document.createElement('img');
    image.src = sourceOf(item);
    image.alt = item.alt ?? '';
    image.loading = 'lazy';
    image.addEventListener('click', () => { if (!swiped) openAt(i); });
    slide.append(image);
    track.append(slide);
  });

  const dots = document.createElement('div');
  dots.className = 'carousel__dots';
  const dotButtons = media.map((_, i) => {
    const dot = document.createElement('button');
    dot.type = 'button';
    dot.setAttribute('aria-label', t('gallery.show', { number: i + 1 }));
    dot.addEventListener('click', () => go(i));
    dots.append(dot);
    return dot;
  });
  const arrow = (label: string, text: string, delta: number) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = `carousel__arrow carousel__arrow--${delta > 0 ? 'next' : 'prev'}`;
    button.setAttribute('aria-label', label);
    button.textContent = text;
    button.addEventListener('click', () => go(index + delta));
    return button;
  };

  const go = (next: number) => {
    index = wrapIndex(next, media.length);
    track.style.transform = `translateX(-${index * 100}%)`;
    dotButtons.forEach((dot, i) => dot.setAttribute('aria-current', String(i === index)));
  };

  root.addEventListener('pointerenter', () => { paused = true; });
  root.addEventListener('pointerleave', () => { paused = false; });
  root.addEventListener('focusin', () => { paused = true; });
  root.addEventListener('focusout', () => { paused = false; });
  root.addEventListener('pointerdown', (event) => { startX = event.clientX; swiped = false; });
  root.addEventListener('pointerup', (event) => {
    if (startX !== null && Math.abs(event.clientX - startX) > SWIPE_PX) {
      swiped = true;
      go(index + (event.clientX < startX ? 1 : -1));
    }
    startX = null;
  });

  root.append(track, arrow(t('gallery.previous'), '‹', -1), arrow(t('gallery.next'), '›', 1), dots);
  go(0);

  const timer = media.length > 1
    ? window.setInterval(() => { if (!paused) go(index + 1); }, INTERVAL_MS)
    : undefined;

  return {
    element: root,
    destroy() { if (timer !== undefined) window.clearInterval(timer); },
  };
}
