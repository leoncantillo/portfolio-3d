// Projects from the portfolio API, with a snapshot in the repo so the workshop opens at once.
import snapshot from './data/projects.json';
import { language } from './i18n.ts';
import { API_URL, inLanguage, parseProjects, type Project } from './project-data.ts';

export { MEDIA_BASE, englishText, safeHref, type Media, type Project } from './project-data.ts';
const TIMEOUT_MS = 4000;

// Changing the language reloads the page, so the text is chosen once.
const read = (body: unknown) => parseProjects(body).map((project) => inLanguage(project, language()));

/** The snapshot, at once: the workshop never waits for the API. */
export function snapshotProjects(): Project[] {
  return read(snapshot);
}

/** Fetches the live list in the background; calls onLive only if it answers in time and is valid. */
export function refreshProjects(onLive: (projects: Project[]) => void, fetcher: typeof fetch = fetch) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  fetcher(API_URL, { signal: controller.signal })
    .then((response) => response.json())
    .then((body) => {
      const live = read(body);
      if (live.length > 0) onLive(live);
    })
    .catch(() => {
      // Offline, asleep or blocked: the snapshot stays.
    })
    .finally(() => clearTimeout(timer));
}
